"""
Configuration loader with caching and validation.
Loads YAML configs and provides them to the application.
"""
import os
import yaml
import logging
from typing import Dict, Optional
from pathlib import Path
from datetime import datetime, timedelta
from threading import Lock

from pydantic import ValidationError

from app.config.schema import LaundryConfig, DEFAULT_CONFIG

logger = logging.getLogger(__name__)


class ConfigLoadError(Exception):
    """Raised when config cannot be loaded."""
    pass


class ConfigValidationError(Exception):
    """Raised when config fails validation."""
    pass


class ConfigCache:
    """Thread-safe config cache with TTL."""

    def __init__(self, ttl_seconds: int = 300):
        self._cache: Dict[str, tuple[LaundryConfig, datetime]] = {}
        self._lock = Lock()
        self._ttl = timedelta(seconds=ttl_seconds)

    def get(self, laundry_id: str) -> Optional[LaundryConfig]:
        """Get config from cache if not expired."""
        with self._lock:
            if laundry_id not in self._cache:
                return None
            config, cached_at = self._cache[laundry_id]
            if datetime.utcnow() - cached_at > self._ttl:
                del self._cache[laundry_id]
                return None
            return config

    def set(self, laundry_id: str, config: LaundryConfig) -> None:
        """Store config in cache."""
        with self._lock:
            self._cache[laundry_id] = (config, datetime.utcnow())

    def invalidate(self, laundry_id: str) -> None:
        """Remove config from cache."""
        with self._lock:
            self._cache.pop(laundry_id, None)

    def invalidate_all(self) -> None:
        """Clear entire cache."""
        with self._lock:
            self._cache.clear()


class ConfigLoader:
    """
    Loads and validates laundry configurations from YAML files.

    Usage:
        loader = ConfigLoader("/path/to/configs")
        config = loader.get_config("laundry_001")
    """

    def __init__(
        self,
        config_dir: Optional[str] = None,
        cache_ttl_seconds: int = 300,
    ):
        self._config_dir = Path(config_dir or os.getenv(
            "LAUNDRY_CONFIG_DIR",
            "/app/configs/laundries"
        ))
        self._cache = ConfigCache(ttl_seconds=cache_ttl_seconds)
        self._db_cache: Dict[str, LaundryConfig] = {}  # For DB-stored configs

        # Ensure config directory exists
        self._config_dir.mkdir(parents=True, exist_ok=True)

    def get_config(self, laundry_id: str) -> LaundryConfig:
        """
        Get configuration for a laundry.

        Priority:
        1. Cache
        2. YAML file
        3. Database (if stored there)
        4. Default config
        """
        # Check cache first
        cached = self._cache.get(laundry_id)
        if cached:
            return cached

        # Try loading from file
        config = self._load_from_file(laundry_id)
        if config:
            self._cache.set(laundry_id, config)
            return config

        # Check DB cache (for configs stored in database)
        if laundry_id in self._db_cache:
            return self._db_cache[laundry_id]

        # Return default with warning
        logger.warning(
            f"No config found for laundry '{laundry_id}', using defaults"
        )
        return self._get_default_for(laundry_id)

    def _load_from_file(self, laundry_id: str) -> Optional[LaundryConfig]:
        """Load config from YAML file."""
        # Try multiple naming conventions
        possible_paths = [
            self._config_dir / f"{laundry_id}.yaml",
            self._config_dir / f"{laundry_id}.yml",
            self._config_dir / laundry_id / "config.yaml",
        ]

        for path in possible_paths:
            if path.exists():
                return self._parse_yaml_file(path, laundry_id)

        return None

    def _parse_yaml_file(
        self,
        path: Path,
        expected_id: str,
    ) -> Optional[LaundryConfig]:
        """Parse and validate a YAML config file."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw_config = yaml.safe_load(f)

            if not raw_config:
                logger.error(f"Empty config file: {path}")
                return None

            # Validate with Pydantic
            config = LaundryConfig(**raw_config)

            # Verify ID matches filename
            if config.laundry_id != expected_id:
                logger.warning(
                    f"Config ID mismatch: file={expected_id}, config={config.laundry_id}"
                )

            logger.info(f"Loaded config for '{config.laundry_id}' from {path}")
            return config

        except yaml.YAMLError as e:
            logger.error(f"YAML parse error in {path}: {e}")
            return None
        except ValidationError as e:
            logger.error(f"Config validation error in {path}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error loading config from {path}: {e}")
            return None

    def _get_default_for(self, laundry_id: str) -> LaundryConfig:
        """Create a default config for a laundry."""
        default = DEFAULT_CONFIG.model_copy(deep=True)
        # Override the ID to match requested laundry
        default.laundry_id = laundry_id
        return default

    def register_db_config(
        self,
        laundry_id: str,
        config_dict: dict,
    ) -> LaundryConfig:
        """
        Register a config from database (for migration from DB-stored settings).

        This allows gradual migration from DB to YAML configs.
        """
        try:
            config = LaundryConfig(**config_dict)
            self._db_cache[laundry_id] = config
            return config
        except ValidationError as e:
            logger.error(f"Invalid DB config for '{laundry_id}': {e}")
            return self._get_default_for(laundry_id)

    def reload_config(self, laundry_id: str) -> LaundryConfig:
        """Force reload a config (bypass cache)."""
        self._cache.invalidate(laundry_id)
        return self.get_config(laundry_id)

    def reload_all(self) -> None:
        """Reload all configs."""
        self._cache.invalidate_all()

    def list_available_configs(self) -> list[str]:
        """List all available config files."""
        configs = []
        for path in self._config_dir.glob("*.yaml"):
            configs.append(path.stem)
        for path in self._config_dir.glob("*.yml"):
            configs.append(path.stem)
        return sorted(set(configs))

    def validate_config_file(self, path: str) -> tuple[bool, Optional[str]]:
        """
        Validate a config file without loading it into cache.
        Returns (is_valid, error_message).
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw_config = yaml.safe_load(f)
            LaundryConfig(**raw_config)
            return True, None
        except yaml.YAMLError as e:
            return False, f"YAML error: {e}"
        except ValidationError as e:
            return False, f"Validation error: {e}"
        except Exception as e:
            return False, f"Error: {e}"


# Global loader instance (singleton pattern)
_loader: Optional[ConfigLoader] = None


def get_config_loader() -> ConfigLoader:
    """Get or create the global config loader."""
    global _loader
    if _loader is None:
        _loader = ConfigLoader()
    return _loader


def get_laundry_config(laundry_id: str) -> LaundryConfig:
    """Convenience function to get a laundry config."""
    return get_config_loader().get_config(laundry_id)
