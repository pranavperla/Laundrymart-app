"""
Config-aware messaging service.

This service wraps WhatsApp functionality and uses RulesEngine
for all business decisions about messaging.
"""
from typing import Optional
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant
from app.models.customer import Customer
from app.models.order import Order
from app.config.tenant_bridge import get_tenant_rules_engine
from app.config.rules_engine import RulesEngine


class MessagingService:
    """
    Config-driven messaging service.

    All messaging decisions go through RulesEngine.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def should_send_whatsapp(self, tenant: Tenant) -> bool:
        """Check if WhatsApp should be sent based on config."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.should_auto_send_whatsapp()

    async def get_message_content(
        self,
        tenant: Tenant,
        template_name: str,
        order: Optional[Order] = None,
        customer: Optional[Customer] = None,
        **extra_params,
    ) -> str:
        """
        Get formatted message content using config templates.

        Falls back to default templates if custom not defined.
        """
        rules = await get_tenant_rules_engine(self.db, tenant.id)

        # Build params
        params = {
            "laundry_name": rules.display_name,
            "phone": rules.phone,
            "address": rules.address or "",
            **extra_params,
        }

        if order:
            params.update({
                "order_id": f"{order.order_number:04d}",
                "amount": f"{rules.currency} {order.total_amount:.0f}",
                "status": order.status.value.replace("_", " ").title(),
                "ready_date": self._format_date(order.expected_ready_at),
            })

            # Generate payment link if enabled
            if rules.should_include_payment_link():
                payment_link = rules.generate_upi_link(
                    order.total_amount,
                    f"#{order.order_number:04d}",
                )
                params["payment_link"] = payment_link or ""

        if customer:
            params.update({
                "customer_name": customer.name or "Customer",
                "customer_phone": customer.phone,
            })

        # Format using rules engine (uses config templates)
        return rules.format_message(template_name, **params)

    async def get_owner_response_timeout(self, tenant: Tenant) -> int:
        """Get owner response timeout in minutes."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.get_owner_response_timeout()

    async def calculate_response_deadline(
        self,
        tenant: Tenant,
        from_time: Optional[datetime] = None,
    ) -> datetime:
        """Calculate when owner should respond by."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.calculate_response_deadline(from_time)

    async def is_escalation_enabled(self, tenant: Tenant) -> bool:
        """Check if escalation is enabled for tenant."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.is_escalation_enabled()

    async def get_escalation_timeout(self, tenant: Tenant) -> int:
        """Get escalation timeout in minutes."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.get_escalation_timeout()

    def _format_date(self, dt: Optional[datetime]) -> str:
        """Format datetime for message."""
        if not dt:
            return "Soon"
        return dt.strftime("%b %d, %I:%M %p")


class OrderPricingService:
    """
    Config-driven pricing service.

    All pricing calculations go through RulesEngine.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_item_price(
        self,
        tenant: Tenant,
        item_key: str,
        service_type: str = "wash_iron",
    ) -> Optional[Decimal]:
        """Get price for an item from config."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.get_item_price(item_key, service_type)

    async def get_price_list(self, tenant: Tenant) -> list:
        """Get full price list for display."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.get_price_list_for_display()

    async def validate_order_amount(
        self,
        tenant: Tenant,
        amount: Decimal,
    ) -> tuple[bool, str]:
        """Validate order meets minimum amount."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.validate_order_amount(amount)

    async def calculate_express_price(
        self,
        tenant: Tenant,
        base_price: Decimal,
    ) -> Decimal:
        """Calculate express service price with surcharge."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.calculate_express_price(base_price)

    async def get_delivery_fee(self, tenant: Tenant) -> Decimal:
        """Get delivery fee from config."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.get_delivery_fee()


class ServiceAreaService:
    """
    Config-driven service area validation.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def is_location_serviceable(
        self,
        tenant: Tenant,
        pincode: Optional[str] = None,
        area_name: Optional[str] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> tuple[bool, str]:
        """
        Check if location is within service area.

        Owner still needs to validate manually based on config.
        """
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.is_location_serviceable(
            pincode=pincode,
            area_name=area_name,
            lat=lat,
            lng=lng,
        )

    async def can_offer_pickup_delivery(self, tenant: Tenant) -> bool:
        """Check if pickup/delivery is offered."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.can_accept_pickup_delivery()


class OperationsService:
    """
    Config-driven operations validation.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def is_open(self, tenant: Tenant) -> bool:
        """Check if laundry is currently open."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.is_open_now()

    async def is_open_at(self, tenant: Tenant, dt: datetime) -> bool:
        """Check if laundry will be open at a specific time."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.is_open_at(dt)

    async def get_working_hours(self, tenant: Tenant) -> tuple[str, str]:
        """Get working hours."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.get_working_hours()

    async def calculate_expected_ready_time(
        self,
        tenant: Tenant,
        from_time: Optional[datetime] = None,
    ) -> datetime:
        """Calculate when order should be ready."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.calculate_expected_ready_time(from_time)

    async def can_accept_order(
        self,
        tenant: Tenant,
        entry_source: str,
    ) -> tuple[bool, str]:
        """
        Check if tenant can accept an order from given source.
        """
        rules = await get_tenant_rules_engine(self.db, tenant.id)

        if not rules.is_active:
            return False, "Laundry is currently not accepting orders"

        if entry_source == "walk_in" and not rules.can_accept_walkin():
            return False, "Walk-in orders not accepted"

        if entry_source == "phone_call" and not rules.can_accept_phone_order():
            return False, "Phone orders not accepted"

        if entry_source == "whatsapp" and not rules.can_accept_whatsapp_order():
            return False, "WhatsApp orders not accepted"

        return True, "Order can be accepted"

    async def validate_item_count(
        self,
        tenant: Tenant,
        count: int,
    ) -> tuple[bool, str]:
        """Validate number of items in order."""
        rules = await get_tenant_rules_engine(self.db, tenant.id)
        return rules.validate_item_count(count)
