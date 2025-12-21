"""Tests for configuration module."""
import pytest
import tempfile
import os
from pathlib import Path
from decimal import Decimal

import yaml

from app.config.schema import (
    LaundryConfig,
    BrandingConfig,
    OperationsConfig,
    PricingConfig,
    PricingItemConfig,
    ServiceAreaConfig,
    MessagingConfig,
    DEFAULT_CONFIG,
)
from app.config.loader import ConfigLoader, ConfigCache
from app.config.rules_engine import RulesEngine


class TestLaundryConfigSchema:
    """Tests for LaundryConfig Pydantic schema."""

    def test_minimal_config(self):
        """Test creating config with minimal required fields."""
        config = LaundryConfig(
            laundry_id="test_laundry",
            name="Test Laundry",
            phone="+919876543210",
            branding=BrandingConfig(display_name="Test"),
        )
        assert config.laundry_id == "test_laundry"
        assert config.name == "Test Laundry"
        assert config.is_active is True

    def test_phone_normalization(self):
        """Test phone number normalization."""
        config = LaundryConfig(
            laundry_id="test",
            name="Test",
            phone="9876543210",  # Without country code
            branding=BrandingConfig(display_name="Test"),
        )
        assert config.phone == "+919876543210"

    def test_defaults_applied(self):
        """Test that defaults are applied for optional fields."""
        config = LaundryConfig(
            laundry_id="test",
            name="Test",
            phone="+919876543210",
            branding=BrandingConfig(display_name="Test"),
        )
        assert config.operations.default_ready_hours == 24
        assert config.operations.accepts_walkins is True
        assert config.pricing.currency == "INR"
        assert config.messaging.auto_send_whatsapp is True

    def test_pricing_items(self):
        """Test pricing items configuration."""
        config = LaundryConfig(
            laundry_id="test",
            name="Test",
            phone="+919876543210",
            branding=BrandingConfig(display_name="Test"),
            pricing=PricingConfig(
                items={
                    "shirt": PricingItemConfig(price=Decimal("30")),
                    "pant": PricingItemConfig(price=Decimal("40")),
                }
            ),
        )
        assert len(config.pricing.items) == 2
        assert config.pricing.items["shirt"].price == Decimal("30")

    def test_short_phone_normalized(self):
        """Test that short phone numbers are normalized."""
        # Short numbers get normalized with +91 prefix
        config = LaundryConfig(
            laundry_id="test",
            name="Test",
            phone="9876543210",
            branding=BrandingConfig(display_name="Test"),
        )
        assert config.phone.startswith("+91")

    def test_service_area_types(self):
        """Test different service area configurations."""
        # Unlimited
        config1 = LaundryConfig(
            laundry_id="test",
            name="Test",
            phone="+919876543210",
            branding=BrandingConfig(display_name="Test"),
            service_area=ServiceAreaConfig(type="unlimited"),
        )
        assert config1.service_area.type == "unlimited"

        # Pincode
        config2 = LaundryConfig(
            laundry_id="test",
            name="Test",
            phone="+919876543210",
            branding=BrandingConfig(display_name="Test"),
            service_area=ServiceAreaConfig(
                type="pincode",
                allowed_pincodes=["560001", "560002"],
            ),
        )
        assert config2.service_area.type == "pincode"
        assert len(config2.service_area.allowed_pincodes) == 2


class TestDefaultConfig:
    """Tests for default configuration."""

    def test_default_config_exists(self):
        """Test that DEFAULT_CONFIG is valid."""
        assert DEFAULT_CONFIG is not None
        assert DEFAULT_CONFIG.laundry_id == "default"

    def test_default_has_pricing(self):
        """Test that default config has pricing items."""
        assert len(DEFAULT_CONFIG.pricing.items) > 0

    def test_default_config_copy(self):
        """Test that default config can be copied."""
        copy = DEFAULT_CONFIG.model_copy(deep=True)
        copy.laundry_id = "new_id"
        assert copy.laundry_id == "new_id"
        assert DEFAULT_CONFIG.laundry_id == "default"


class TestConfigLoader:
    """Tests for ConfigLoader."""

    def test_loader_creation(self):
        """Test creating a config loader."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = ConfigLoader(config_dir=tmpdir)
            assert loader is not None

    def test_load_yaml_config(self):
        """Test loading config from YAML file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a test config file
            config_data = {
                "laundry_id": "test_yaml",
                "name": "YAML Test Laundry",
                "phone": "+919876543210",
                "branding": {"display_name": "YAML Test"},
            }
            config_path = Path(tmpdir) / "test_yaml.yaml"
            with open(config_path, "w") as f:
                yaml.dump(config_data, f)

            loader = ConfigLoader(config_dir=tmpdir)
            config = loader.get_config("test_yaml")

            assert config.laundry_id == "test_yaml"
            assert config.name == "YAML Test Laundry"

    def test_missing_config_returns_default(self):
        """Test that missing config returns default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = ConfigLoader(config_dir=tmpdir)
            config = loader.get_config("nonexistent")

            assert config.laundry_id == "nonexistent"  # ID is set to requested
            assert config.name == "Default Laundry"

    def test_list_configs(self):
        """Test listing available configs."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test files
            (Path(tmpdir) / "laundry1.yaml").write_text("laundry_id: l1")
            (Path(tmpdir) / "laundry2.yml").write_text("laundry_id: l2")

            loader = ConfigLoader(config_dir=tmpdir)
            configs = loader.list_available_configs()

            assert "laundry1" in configs
            assert "laundry2" in configs

    def test_cache_invalidation(self):
        """Test cache invalidation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            loader = ConfigLoader(config_dir=tmpdir, cache_ttl_seconds=300)

            # Load default (will be cached)
            config1 = loader.get_config("test")
            config2 = loader.get_config("test")
            # Both should have same laundry_id
            assert config1.laundry_id == config2.laundry_id

            # Invalidate and reload
            loader.reload_config("test")
            config3 = loader.get_config("test")
            # Should still work after invalidation
            assert config3.laundry_id == "test"


class TestConfigCache:
    """Tests for ConfigCache."""

    def test_cache_set_get(self):
        """Test basic cache operations."""
        cache = ConfigCache(ttl_seconds=300)
        config = DEFAULT_CONFIG.model_copy(deep=True)

        cache.set("test", config)
        retrieved = cache.get("test")

        assert retrieved is config

    def test_cache_miss(self):
        """Test cache miss returns None."""
        cache = ConfigCache(ttl_seconds=300)
        assert cache.get("nonexistent") is None

    def test_cache_invalidate(self):
        """Test cache invalidation."""
        cache = ConfigCache(ttl_seconds=300)
        config = DEFAULT_CONFIG.model_copy(deep=True)

        cache.set("test", config)
        cache.invalidate("test")

        assert cache.get("test") is None

    def test_cache_invalidate_all(self):
        """Test clearing entire cache."""
        cache = ConfigCache(ttl_seconds=300)
        config = DEFAULT_CONFIG.model_copy(deep=True)

        cache.set("test1", config)
        cache.set("test2", config)
        cache.invalidate_all()

        assert cache.get("test1") is None
        assert cache.get("test2") is None


class TestRulesEngine:
    """Tests for RulesEngine."""

    @pytest.fixture
    def sample_config(self):
        """Create a sample config for testing."""
        return LaundryConfig(
            laundry_id="test",
            name="Test Laundry",
            phone="+919876543210",
            branding=BrandingConfig(display_name="Test Display"),
            operations=OperationsConfig(
                working_days=["mon", "tue", "wed", "thu", "fri"],
                default_ready_hours=24,
                accepts_pickup_delivery=True,
            ),
            pricing=PricingConfig(
                currency="INR",
                minimum_order_amount=Decimal("100"),
                delivery_fee=Decimal("30"),
                express_surcharge_percent=50,
                items={
                    "shirt": PricingItemConfig(price=Decimal("30")),
                    "pant": PricingItemConfig(price=Decimal("40")),
                },
            ),
            service_area=ServiceAreaConfig(
                type="pincode",
                allowed_pincodes=["560001", "560002"],
            ),
        )

    def test_display_name(self, sample_config):
        """Test getting display name."""
        rules = RulesEngine(sample_config)
        assert rules.display_name == "Test Display"

    def test_get_item_price(self, sample_config):
        """Test getting item price."""
        rules = RulesEngine(sample_config)
        assert rules.get_item_price("shirt") == Decimal("30")
        assert rules.get_item_price("pant") == Decimal("40")
        assert rules.get_item_price("nonexistent") is None

    def test_validate_order_amount(self, sample_config):
        """Test order amount validation."""
        rules = RulesEngine(sample_config)

        is_valid, msg = rules.validate_order_amount(Decimal("150"))
        assert is_valid is True

        is_valid, msg = rules.validate_order_amount(Decimal("50"))
        assert is_valid is False
        assert "100" in msg

    def test_location_serviceable_pincode(self, sample_config):
        """Test pincode service area check."""
        rules = RulesEngine(sample_config)

        is_ok, reason = rules.is_location_serviceable(pincode="560001")
        assert is_ok is True

        is_ok, reason = rules.is_location_serviceable(pincode="560099")
        assert is_ok is False

    def test_express_price_calculation(self, sample_config):
        """Test express surcharge calculation."""
        rules = RulesEngine(sample_config)
        base_price = Decimal("100")
        express_price = rules.calculate_express_price(base_price)
        assert express_price == Decimal("150")  # 100 + 50%

    def test_working_hours(self, sample_config):
        """Test working hours retrieval."""
        rules = RulesEngine(sample_config)
        start, end = rules.get_working_hours()
        assert start == "08:00"
        assert end == "21:00"

    def test_can_accept_order_types(self, sample_config):
        """Test order acceptance checks."""
        rules = RulesEngine(sample_config)
        assert rules.can_accept_walkin() is True
        assert rules.can_accept_whatsapp_order() is True
        assert rules.can_accept_pickup_delivery() is True

    def test_upi_link_generation(self, sample_config):
        """Test UPI link generation."""
        # Add UPI ID to config
        sample_config.payments.upi_id = "test@upi"
        rules = RulesEngine(sample_config)

        link = rules.generate_upi_link(Decimal("250"), "#0001")
        assert link is not None
        assert "upi://pay" in link
        # URL-encoded @ becomes %40
        assert "test%40upi" in link or "test@upi" in link
        assert "250" in link

    def test_upi_link_without_id(self, sample_config):
        """Test UPI link returns None when no UPI ID."""
        rules = RulesEngine(sample_config)
        link = rules.generate_upi_link(Decimal("250"), "#0001")
        assert link is None

    def test_response_timeout(self, sample_config):
        """Test owner response timeout."""
        rules = RulesEngine(sample_config)
        timeout = rules.get_owner_response_timeout()
        assert timeout == 15  # Default

    def test_price_list_for_display(self, sample_config):
        """Test getting price list for display."""
        rules = RulesEngine(sample_config)
        price_list = rules.get_price_list_for_display()

        assert len(price_list) == 2
        assert any(p["price"] == 30.0 for p in price_list)
