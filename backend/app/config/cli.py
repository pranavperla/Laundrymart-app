"""
CLI tools for config management.

Usage:
    python -m app.config.cli validate /path/to/config.yaml
    python -m app.config.cli export <tenant_id>
    python -m app.config.cli list
"""
import sys
import argparse
import yaml
from pathlib import Path

from app.config.schema import LaundryConfig
from app.config.loader import get_config_loader


def validate_config(path: str) -> bool:
    """Validate a config file."""
    print(f"Validating: {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            raw_config = yaml.safe_load(f)

        config = LaundryConfig(**raw_config)
        print(f"✅ Valid config for: {config.laundry_id}")
        print(f"   Name: {config.name}")
        print(f"   Phone: {config.phone}")
        print(f"   Pricing items: {len(config.pricing.items)}")
        print(f"   Working days: {', '.join(config.operations.working_days)}")
        print(f"   Active: {config.is_active}")
        return True

    except yaml.YAMLError as e:
        print(f"❌ YAML error: {e}")
        return False
    except Exception as e:
        print(f"❌ Validation error: {e}")
        return False


def list_configs() -> None:
    """List all available configs."""
    loader = get_config_loader()
    configs = loader.list_available_configs()

    if not configs:
        print("No configs found.")
        return

    print(f"Found {len(configs)} config(s):")
    for config_id in configs:
        try:
            config = loader.get_config(config_id)
            status = "✅" if config.is_active else "❌"
            print(f"  {status} {config_id}: {config.name}")
        except Exception as e:
            print(f"  ⚠️  {config_id}: Error loading - {e}")


def validate_all() -> bool:
    """Validate all config files in directory."""
    loader = get_config_loader()
    config_dir = loader._config_dir

    all_valid = True
    files = list(config_dir.glob("*.yaml")) + list(config_dir.glob("*.yml"))

    if not files:
        print(f"No config files found in {config_dir}")
        return True

    print(f"Validating {len(files)} config(s) in {config_dir}...\n")

    for path in files:
        if not validate_config(str(path)):
            all_valid = False
        print()

    if all_valid:
        print("✅ All configs valid!")
    else:
        print("❌ Some configs have errors")

    return all_valid


def main():
    parser = argparse.ArgumentParser(description="LaundryOS Config CLI")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # validate command
    validate_parser = subparsers.add_parser("validate", help="Validate a config file")
    validate_parser.add_argument("path", nargs="?", help="Path to config file (or all if omitted)")

    # list command
    subparsers.add_parser("list", help="List all available configs")

    args = parser.parse_args()

    if args.command == "validate":
        if args.path:
            success = validate_config(args.path)
        else:
            success = validate_all()
        sys.exit(0 if success else 1)

    elif args.command == "list":
        list_configs()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
