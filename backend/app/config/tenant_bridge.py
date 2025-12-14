"""
Tenant-Config Bridge.

Provides seamless transition from DB-stored tenant settings to YAML configs.
This allows gradual migration without breaking existing code.
"""
from typing import Optional
from decimal import Decimal
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.tenant import Tenant
from app.config.schema import (
    LaundryConfig,
    BrandingConfig,
    OperationsConfig,
    WorkingHoursConfig,
    PricingConfig,
    PricingItemConfig,
    ServiceAreaConfig,
    MessagingConfig,
    PaymentsConfig,
    ResponsivenessConfig,
    LimitsConfig,
)
from app.config.loader import get_config_loader
from app.config.rules_engine import RulesEngine


def tenant_to_config(tenant: Tenant) -> LaundryConfig:
    """
    Convert a Tenant DB model to LaundryConfig.

    This is used for:
    1. Migration from DB to YAML
    2. Runtime bridging when no YAML exists
    """
    settings = tenant.settings or {}
    price_list = tenant.price_list or []

    # Convert price list to pricing items
    pricing_items = {}
    for item in price_list:
        # Generate a key from item name
        key = item.get("item", "unknown").lower().replace(" ", "_").replace("(", "").replace(")", "")
        pricing_items[key] = PricingItemConfig(
            price=Decimal(str(item.get("price", 0))),
            description=item.get("item"),
        )

    # Build working hours
    working_hours_raw = settings.get("working_hours", {})
    working_hours = WorkingHoursConfig(
        start=working_hours_raw.get("open", "08:00"),
        end=working_hours_raw.get("close", "21:00"),
    )

    return LaundryConfig(
        laundry_id=str(tenant.id),
        name=tenant.name,
        phone=tenant.phone,
        whatsapp_phone=tenant.whatsapp_phone,
        address=tenant.address,
        city=tenant.city or "Bangalore",
        branding=BrandingConfig(
            display_name=tenant.name,
        ),
        operations=OperationsConfig(
            working_hours=working_hours,
            default_ready_hours=settings.get("default_ready_hours", 24),
        ),
        pricing=PricingConfig(
            currency=settings.get("currency", "INR"),
            items=pricing_items,
        ),
        messaging=MessagingConfig(
            auto_send_whatsapp=settings.get("auto_send_whatsapp", True),
        ),
        payments=PaymentsConfig(
            upi_id=tenant.upi_id,
            upi_merchant_name=tenant.name,
        ),
        responsiveness=ResponsivenessConfig(
            owner_response_timeout_minutes=settings.get("owner_response_timeout_minutes", 15),
            escalation_enabled=settings.get("escalation_enabled", True),
            escalation_sms_after_minutes=settings.get("escalation_sms_after_minutes", 30),
        ),
        is_active=tenant.is_active,
    )


def config_to_tenant_settings(config: LaundryConfig) -> dict:
    """
    Convert LaundryConfig back to tenant settings dict.
    Used for backwards compatibility with existing code.
    """
    return {
        "working_hours": {
            "open": config.operations.working_hours.start,
            "close": config.operations.working_hours.end,
        },
        "default_ready_hours": config.operations.default_ready_hours,
        "auto_send_whatsapp": config.messaging.auto_send_whatsapp,
        "currency": config.pricing.currency,
        "owner_response_timeout_minutes": config.responsiveness.owner_response_timeout_minutes,
        "escalation_enabled": config.responsiveness.escalation_enabled,
        "escalation_sms_after_minutes": config.responsiveness.escalation_sms_after_minutes,
    }


def config_to_price_list(config: LaundryConfig) -> list:
    """Convert config pricing to price list format."""
    return [
        {
            "item": item.description or key,
            "price": float(item.price),
        }
        for key, item in config.pricing.items.items()
    ]


class TenantConfigBridge:
    """
    Bridge between Tenant model and LaundryConfig.

    Provides a unified way to access configuration regardless of
    whether it's stored in DB or YAML.

    Priority:
    1. YAML config file (if exists)
    2. DB-stored settings (converted to config)
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self._loader = get_config_loader()

    async def get_rules_engine(self, tenant_id: uuid.UUID) -> RulesEngine:
        """
        Get RulesEngine for a tenant.

        This is the primary method to use in business logic.
        """
        config = await self.get_config(tenant_id)
        return RulesEngine(config)

    async def get_config(self, tenant_id: uuid.UUID) -> LaundryConfig:
        """
        Get config for a tenant, from YAML or DB.
        """
        tenant_id_str = str(tenant_id)

        # Try YAML first
        yaml_config = self._loader._load_from_file(tenant_id_str)
        if yaml_config:
            return yaml_config

        # Fall back to DB
        tenant = await self._get_tenant(tenant_id)
        if tenant:
            return tenant_to_config(tenant)

        # Ultimate fallback
        from app.config.schema import DEFAULT_CONFIG
        default = DEFAULT_CONFIG.model_copy(deep=True)
        default.laundry_id = tenant_id_str
        return default

    async def _get_tenant(self, tenant_id: uuid.UUID) -> Optional[Tenant]:
        """Load tenant from database."""
        result = await self.db.execute(
            select(Tenant).where(Tenant.id == tenant_id)
        )
        return result.scalar_one_or_none()

    async def export_tenant_to_yaml(self, tenant_id: uuid.UUID) -> str:
        """
        Export a tenant's DB config as YAML string.
        Useful for migration.
        """
        import yaml

        tenant = await self._get_tenant(tenant_id)
        if not tenant:
            raise ValueError(f"Tenant {tenant_id} not found")

        config = tenant_to_config(tenant)
        return yaml.dump(
            config.model_dump(),
            default_flow_style=False,
            allow_unicode=True,
            sort_keys=False,
        )


async def get_tenant_rules_engine(
    db: AsyncSession,
    tenant_id: uuid.UUID,
) -> RulesEngine:
    """
    Convenience function to get RulesEngine for a tenant.

    Usage:
        rules = await get_tenant_rules_engine(db, tenant.id)
        if rules.can_accept_whatsapp_order():
            ...
    """
    bridge = TenantConfigBridge(db)
    return await bridge.get_rules_engine(tenant_id)
