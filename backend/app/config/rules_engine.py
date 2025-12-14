"""
Rules Engine - Config-driven business logic.

This module provides a clean interface for business logic to query
configuration without directly accessing raw config values.

All business decisions go through this layer.
"""
from datetime import datetime, time, timedelta
from decimal import Decimal
from typing import Optional, List, Tuple
from math import radians, sin, cos, sqrt, atan2

from app.config.schema import LaundryConfig, PricingItemConfig
from app.config.loader import get_laundry_config


class RulesEngine:
    """
    Configuration-driven rules engine.

    Provides business logic queries based on laundry config.
    Never returns raw config - only answers specific questions.
    """

    def __init__(self, config: LaundryConfig):
        self._config = config

    @classmethod
    def for_laundry(cls, laundry_id: str) -> "RulesEngine":
        """Create a RulesEngine for a specific laundry."""
        config = get_laundry_config(laundry_id)
        return cls(config)

    # ─────────────────────────────────────────────────────────────
    # Identity & Branding
    # ─────────────────────────────────────────────────────────────

    @property
    def laundry_id(self) -> str:
        return self._config.laundry_id

    @property
    def display_name(self) -> str:
        return self._config.branding.display_name

    @property
    def phone(self) -> str:
        return self._config.phone

    @property
    def whatsapp_phone(self) -> str:
        return self._config.whatsapp_phone or self._config.phone

    @property
    def address(self) -> Optional[str]:
        return self._config.address

    @property
    def upi_id(self) -> Optional[str]:
        return self._config.payments.upi_id

    @property
    def is_active(self) -> bool:
        return self._config.is_active

    # ─────────────────────────────────────────────────────────────
    # Operations
    # ─────────────────────────────────────────────────────────────

    def is_open_now(self) -> bool:
        """Check if laundry is currently open."""
        now = datetime.now()
        return self.is_open_at(now)

    def is_open_at(self, dt: datetime) -> bool:
        """Check if laundry is open at a specific time."""
        # Check day of week
        day_name = dt.strftime("%a").lower()
        if day_name not in self._config.operations.working_days:
            return False

        # Check time
        current_time = dt.time()
        start = self._parse_time(self._config.operations.working_hours.start)
        end = self._parse_time(self._config.operations.working_hours.end)

        return start <= current_time <= end

    def get_working_hours(self) -> Tuple[str, str]:
        """Get working hours as (start, end) tuple."""
        ops = self._config.operations
        return ops.working_hours.start, ops.working_hours.end

    def get_working_days(self) -> List[str]:
        """Get list of working days."""
        return self._config.operations.working_days.copy()

    def get_default_ready_hours(self) -> int:
        """Get default hours until order is ready."""
        return self._config.operations.default_ready_hours

    def calculate_expected_ready_time(
        self,
        from_time: Optional[datetime] = None,
    ) -> datetime:
        """Calculate when order should be ready."""
        base = from_time or datetime.utcnow()
        hours = self._config.operations.default_ready_hours
        return base + timedelta(hours=hours)

    def can_accept_walkin(self) -> bool:
        """Check if walk-in orders are accepted."""
        return self._config.operations.accepts_walkins

    def can_accept_phone_order(self) -> bool:
        """Check if phone orders are accepted."""
        return self._config.operations.accepts_phone_orders

    def can_accept_whatsapp_order(self) -> bool:
        """Check if WhatsApp orders are accepted."""
        return self._config.operations.accepts_whatsapp_orders

    def can_accept_pickup_delivery(self) -> bool:
        """Check if pickup/delivery is offered."""
        return self._config.operations.accepts_pickup_delivery

    def get_max_orders_per_slot(self) -> int:
        """Get maximum orders per time slot."""
        return self._config.operations.max_orders_per_slot

    def get_slot_duration_minutes(self) -> int:
        """Get slot duration in minutes."""
        return self._config.operations.slot_duration_minutes

    # ─────────────────────────────────────────────────────────────
    # Pricing
    # ─────────────────────────────────────────────────────────────

    @property
    def currency(self) -> str:
        return self._config.pricing.currency

    def get_item_price(
        self,
        item_key: str,
        service_type: str = "wash_iron",
    ) -> Optional[Decimal]:
        """
        Get price for an item.
        Returns None if item not found.
        """
        item = self._config.pricing.items.get(item_key)
        if not item:
            return None
        if service_type not in item.service_types:
            return None
        return item.price

    def get_all_pricing(self) -> dict:
        """Get all pricing items as a dict for display."""
        return {
            key: {
                "price": float(item.price),
                "unit": item.unit,
                "description": item.description or key,
            }
            for key, item in self._config.pricing.items.items()
        }

    def get_price_list_for_display(self) -> List[dict]:
        """Get price list formatted for customer display."""
        return [
            {
                "item": item.description or key,
                "price": float(item.price),
                "unit": item.unit,
            }
            for key, item in self._config.pricing.items.items()
        ]

    def get_minimum_order_amount(self) -> Decimal:
        """Get minimum order value."""
        return self._config.pricing.minimum_order_amount

    def get_delivery_fee(self) -> Decimal:
        """Get delivery fee."""
        return self._config.pricing.delivery_fee

    def calculate_express_price(self, base_price: Decimal) -> Decimal:
        """Calculate express service price."""
        surcharge = self._config.pricing.express_surcharge_percent
        return base_price * (1 + Decimal(surcharge) / 100)

    def validate_order_amount(self, amount: Decimal) -> Tuple[bool, str]:
        """
        Validate if order amount meets minimum.
        Returns (is_valid, message).
        """
        minimum = self._config.pricing.minimum_order_amount
        if amount < minimum:
            return False, f"Minimum order is {self.currency} {minimum}"
        return True, ""

    # ─────────────────────────────────────────────────────────────
    # Service Area
    # ─────────────────────────────────────────────────────────────

    def is_location_serviceable(
        self,
        pincode: Optional[str] = None,
        area_name: Optional[str] = None,
        lat: Optional[float] = None,
        lng: Optional[float] = None,
    ) -> Tuple[bool, str]:
        """
        Check if a location is within service area.
        Returns (is_serviceable, reason).
        """
        area_config = self._config.service_area

        if area_config.type == "unlimited":
            return True, "Service available"

        if area_config.type == "pincode" and pincode:
            if pincode in area_config.allowed_pincodes:
                return True, "Pincode is serviceable"
            return False, f"Pincode {pincode} is outside service area"

        if area_config.type == "manual" and area_name:
            # Case-insensitive area matching
            allowed_lower = [a.lower() for a in area_config.allowed_areas]
            if area_name.lower() in allowed_lower:
                return True, "Area is serviceable"
            return False, f"Area '{area_name}' is outside service area"

        if area_config.type == "radius" and lat and lng:
            if area_config.center_lat and area_config.center_lng and area_config.radius_km:
                distance = self._haversine_distance(
                    area_config.center_lat,
                    area_config.center_lng,
                    lat,
                    lng,
                )
                if distance <= area_config.radius_km:
                    return True, f"Location is {distance:.1f}km away"
                return False, f"Location is {distance:.1f}km away (max: {area_config.radius_km}km)"

        # Can't determine - default to serviceable but flag for manual check
        return True, "Location needs manual verification"

    def _haversine_distance(
        self,
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float,
    ) -> float:
        """Calculate distance between two points in km."""
        R = 6371  # Earth's radius in km

        lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
        dlat = lat2 - lat1
        dlng = lng2 - lng1

        a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))

        return R * c

    # ─────────────────────────────────────────────────────────────
    # Messaging
    # ─────────────────────────────────────────────────────────────

    @property
    def language(self) -> str:
        return self._config.messaging.language

    def get_message_template(self, template_name: str) -> str:
        """Get a message template by name."""
        templates = self._config.messaging.templates
        return getattr(templates, template_name, "")

    def format_message(self, template_name: str, **kwargs) -> str:
        """
        Format a message template with variables.
        Always injects laundry_name automatically.
        """
        template = self.get_message_template(template_name)
        if not template:
            return ""

        # Always add laundry name
        kwargs["laundry_name"] = self.display_name
        kwargs["phone"] = self.phone

        try:
            return template.format(**kwargs)
        except KeyError as e:
            # Missing variable - return template with error note
            return f"{template} [missing: {e}]"

    def should_auto_send_whatsapp(self) -> bool:
        """Check if WhatsApp should be sent automatically."""
        return self._config.messaging.auto_send_whatsapp

    def should_include_payment_link(self) -> bool:
        """Check if payment link should be included in messages."""
        return self._config.messaging.include_payment_link

    # ─────────────────────────────────────────────────────────────
    # Responsiveness
    # ─────────────────────────────────────────────────────────────

    def get_owner_response_timeout(self) -> int:
        """Get owner response timeout in minutes."""
        return self._config.responsiveness.owner_response_timeout_minutes

    def get_escalation_timeout(self) -> int:
        """Get escalation timeout in minutes."""
        return self._config.responsiveness.escalation_sms_after_minutes

    def is_escalation_enabled(self) -> bool:
        """Check if escalation is enabled."""
        return self._config.responsiveness.escalation_enabled

    def calculate_response_deadline(
        self,
        from_time: Optional[datetime] = None,
    ) -> datetime:
        """Calculate when owner should respond by."""
        base = from_time or datetime.utcnow()
        minutes = self._config.responsiveness.owner_response_timeout_minutes
        return base + timedelta(minutes=minutes)

    # ─────────────────────────────────────────────────────────────
    # Limits
    # ─────────────────────────────────────────────────────────────

    def get_max_items_per_order(self) -> int:
        """Get maximum items allowed in a single order."""
        return self._config.limits.max_items_per_order

    def get_max_pending_orders(self) -> int:
        """Get maximum pending orders allowed."""
        return self._config.limits.max_pending_orders

    def validate_item_count(self, count: int) -> Tuple[bool, str]:
        """Validate number of items in order."""
        max_items = self._config.limits.max_items_per_order
        if count > max_items:
            return False, f"Maximum {max_items} items per order"
        return True, ""

    # ─────────────────────────────────────────────────────────────
    # Payments
    # ─────────────────────────────────────────────────────────────

    def get_accepted_payment_methods(self) -> List[str]:
        """Get list of accepted payment methods."""
        return self._config.payments.methods.copy()

    def generate_upi_link(self, amount: Decimal, order_id: str) -> Optional[str]:
        """Generate UPI payment link if configured."""
        if not self._config.payments.upi_id:
            return None

        from urllib.parse import quote
        merchant_name = (
            self._config.payments.upi_merchant_name
            or self.display_name
        )

        return (
            f"upi://pay?"
            f"pa={quote(self._config.payments.upi_id)}&"
            f"pn={quote(merchant_name)}&"
            f"am={amount}&"
            f"tn={quote(f'Order {order_id}')}"
        )

    # ─────────────────────────────────────────────────────────────
    # Utility
    # ─────────────────────────────────────────────────────────────

    def _parse_time(self, time_str: str) -> time:
        """Parse HH:MM string to time object."""
        parts = time_str.split(":")
        return time(int(parts[0]), int(parts[1]))

    def to_dict(self) -> dict:
        """Export config as dict (for API responses)."""
        return self._config.model_dump()


# Convenience function
def get_rules_engine(laundry_id: str) -> RulesEngine:
    """Get a RulesEngine for a laundry."""
    return RulesEngine.for_laundry(laundry_id)
