"""
Configuration schema definitions using Pydantic.
All laundry-specific business rules are defined here.
"""
from typing import Optional, Dict, List, Literal
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator


class BrandingConfig(BaseModel):
    """Branding configuration."""
    display_name: str
    logo_url: Optional[str] = None
    tagline: Optional[str] = None


class WorkingHoursConfig(BaseModel):
    """Working hours configuration."""
    start: str = "08:00"  # HH:MM format
    end: str = "21:00"

    @field_validator("start", "end")
    @classmethod
    def validate_time_format(cls, v: str) -> str:
        """Validate HH:MM format."""
        parts = v.split(":")
        if len(parts) != 2:
            raise ValueError("Time must be in HH:MM format")
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Invalid time value")
        return v


class OperationsConfig(BaseModel):
    """Operations configuration."""
    working_days: List[str] = ["mon", "tue", "wed", "thu", "fri", "sat"]
    working_hours: WorkingHoursConfig = Field(default_factory=WorkingHoursConfig)
    slot_duration_minutes: int = Field(default=180, ge=30, le=480)
    default_ready_hours: int = Field(default=24, ge=1, le=168)
    accepts_walkins: bool = True
    accepts_phone_orders: bool = True
    accepts_whatsapp_orders: bool = True
    accepts_pickup_delivery: bool = False
    max_orders_per_day: Optional[int] = None
    max_orders_per_slot: int = Field(default=15, ge=1)


class PricingItemConfig(BaseModel):
    """Single pricing item."""
    price: Decimal = Field(..., ge=0)
    unit: str = "piece"  # piece, kg, pair
    description: Optional[str] = None
    service_types: List[str] = ["wash_iron"]  # wash_iron, iron_only, dry_clean


class PricingConfig(BaseModel):
    """Pricing configuration."""
    currency: str = "INR"
    items: Dict[str, PricingItemConfig] = Field(default_factory=dict)
    minimum_order_amount: Decimal = Field(default=Decimal("0"), ge=0)
    delivery_fee: Decimal = Field(default=Decimal("0"), ge=0)
    express_surcharge_percent: int = Field(default=50, ge=0, le=200)


class ServiceAreaConfig(BaseModel):
    """Service area configuration."""
    type: Literal["unlimited", "manual", "radius", "pincode"] = "unlimited"
    radius_km: Optional[float] = None
    center_lat: Optional[float] = None
    center_lng: Optional[float] = None
    allowed_pincodes: List[str] = Field(default_factory=list)
    allowed_areas: List[str] = Field(default_factory=list)  # Manual area names


class MessageTemplateConfig(BaseModel):
    """Message template configuration."""
    order_pending: str = "Request received for order #{order_id}. We're checking availability."
    order_confirmed: str = "Order #{order_id} confirmed! Expected ready: {ready_date}"
    order_rejected: str = "Sorry, we cannot accept order #{order_id}. {rejection_reason}"
    status_update: str = "Order #{order_id} status: {status}"
    ready_notification: str = "Order #{order_id} is ready! Amount: {amount}"
    payment_reminder: str = "Reminder: Order #{order_id} - {amount} pending"
    checking_availability: str = "Still checking availability for #{order_id}. Thank you for waiting."


class MessagingConfig(BaseModel):
    """Messaging configuration."""
    language: str = "en"
    templates: MessageTemplateConfig = Field(default_factory=MessageTemplateConfig)
    auto_send_whatsapp: bool = True
    include_payment_link: bool = True


class PaymentsConfig(BaseModel):
    """Payments configuration."""
    methods: List[str] = ["cash", "upi"]
    upi_id: Optional[str] = None
    upi_merchant_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_ifsc: Optional[str] = None


class ResponsivenessConfig(BaseModel):
    """Owner responsiveness configuration."""
    owner_response_timeout_minutes: int = Field(default=15, ge=5, le=120)
    escalation_enabled: bool = True
    escalation_sms_after_minutes: int = Field(default=30, ge=10, le=180)
    auto_reject_after_minutes: Optional[int] = None  # None = never auto-reject


class LimitsConfig(BaseModel):
    """System limits configuration."""
    max_items_per_order: int = Field(default=50, ge=1, le=200)
    max_messages_per_day: int = Field(default=100, ge=10)
    max_pending_orders: int = Field(default=50, ge=1)


class LaundryConfig(BaseModel):
    """
    Complete laundry configuration.
    This is the root schema for per-laundry YAML files.
    """
    laundry_id: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    phone: str = Field(..., min_length=10, max_length=15)
    whatsapp_phone: Optional[str] = None
    address: Optional[str] = None
    city: str = "Bangalore"

    branding: BrandingConfig
    operations: OperationsConfig = Field(default_factory=OperationsConfig)
    pricing: PricingConfig = Field(default_factory=PricingConfig)
    service_area: ServiceAreaConfig = Field(default_factory=ServiceAreaConfig)
    messaging: MessagingConfig = Field(default_factory=MessagingConfig)
    payments: PaymentsConfig = Field(default_factory=PaymentsConfig)
    responsiveness: ResponsivenessConfig = Field(default_factory=ResponsivenessConfig)
    limits: LimitsConfig = Field(default_factory=LimitsConfig)

    # Metadata
    config_version: str = "1.0"
    is_active: bool = True

    @field_validator("phone", "whatsapp_phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        """Basic phone validation."""
        if v is None:
            return v
        # Remove spaces and dashes
        cleaned = v.replace(" ", "").replace("-", "")
        if not cleaned.startswith("+"):
            cleaned = f"+91{cleaned[-10:]}"
        return cleaned


# Default configuration for fallback
DEFAULT_CONFIG = LaundryConfig(
    laundry_id="default",
    name="Default Laundry",
    phone="+910000000000",
    branding=BrandingConfig(display_name="Laundry"),
    pricing=PricingConfig(
        items={
            "shirt_wash_iron": PricingItemConfig(price=Decimal("30"), description="Shirt (Wash & Iron)"),
            "shirt_iron": PricingItemConfig(price=Decimal("15"), description="Shirt (Iron only)"),
            "pant_wash_iron": PricingItemConfig(price=Decimal("40"), description="Pant (Wash & Iron)"),
            "pant_iron": PricingItemConfig(price=Decimal("20"), description="Pant (Iron only)"),
            "saree": PricingItemConfig(price=Decimal("80"), description="Saree"),
            "bedsheet_single": PricingItemConfig(price=Decimal("50"), description="Bedsheet (Single)"),
            "bedsheet_double": PricingItemConfig(price=Decimal("80"), description="Bedsheet (Double)"),
            "blanket": PricingItemConfig(price=Decimal("150"), description="Blanket"),
            "curtain": PricingItemConfig(price=Decimal("100"), unit="panel", description="Curtain"),
        }
    ),
)
