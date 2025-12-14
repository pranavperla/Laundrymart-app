"""Order schemas."""
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

from app.models.order import OrderStatus, PaymentStatus, ServiceType, EntrySource
from app.schemas.common import PaginationMeta


class OrderItem(BaseModel):
    """Single order item."""
    name: str = Field(..., min_length=1, max_length=100)
    qty: int = Field(..., ge=1, le=100)
    price: Decimal = Field(..., ge=0)
    total: Optional[Decimal] = None

    def model_post_init(self, __context):
        """Calculate total if not provided."""
        if self.total is None:
            self.total = self.price * self.qty


class OrderCreate(BaseModel):
    """Request to create an order."""
    customer_phone: str = Field(..., description="Customer phone number")
    customer_name: Optional[str] = Field(None, max_length=255)
    items: List[OrderItem] = Field(..., min_length=1)
    service_type: ServiceType = ServiceType.WASH_IRON
    pickup_delivery: bool = False
    expected_ready_at: Optional[datetime] = None
    notes: Optional[str] = None
    send_whatsapp: bool = True
    # Entry source determines workflow
    entry_source: EntrySource = EntrySource.DASHBOARD
    # Location for pickup/delivery
    customer_address: Optional[str] = Field(None, max_length=500)
    customer_location_pin: Optional[str] = Field(None, max_length=500)

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        """Normalize phone number."""
        import phonenumbers
        try:
            parsed = phonenumbers.parse(v, "IN")
            return phonenumbers.format_number(
                parsed, phonenumbers.PhoneNumberFormat.E164
            )
        except phonenumbers.NumberParseException:
            raise ValueError("Invalid phone number")


class OrderUpdate(BaseModel):
    """Request to update an order."""
    items: Optional[List[OrderItem]] = None
    notes: Optional[str] = None
    internal_notes: Optional[str] = None
    expected_ready_at: Optional[datetime] = None
    pickup_delivery: Optional[bool] = None


class OrderStatusUpdate(BaseModel):
    """Request to update order status."""
    status: OrderStatus
    send_whatsapp: bool = True
    notes: Optional[str] = None


class BulkStatusUpdate(BaseModel):
    """Request to update multiple orders."""
    order_ids: List[UUID] = Field(..., min_length=1, max_length=50)
    status: OrderStatus
    send_whatsapp: bool = True


class OrderConfirmRequest(BaseModel):
    """Request to confirm a pending order."""
    expected_ready_at: Optional[datetime] = None
    location_validated: bool = False  # Owner confirms location is acceptable
    send_whatsapp: bool = True


class OrderRejectRequest(BaseModel):
    """Request to reject a pending order."""
    reason: str = Field(..., min_length=1, max_length=500)
    send_whatsapp: bool = True


class CustomerBrief(BaseModel):
    """Brief customer info in order response."""
    id: UUID
    name: Optional[str]
    phone: str
    total_orders: int = 0

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    """Single order response."""
    id: UUID
    order_number: int
    display_id: str
    customer: CustomerBrief
    items: List[OrderItem]
    subtotal: Decimal
    discount: Decimal
    total_amount: Decimal
    status: OrderStatus
    payment_status: PaymentStatus
    service_type: ServiceType
    pickup_delivery: bool
    expected_ready_at: Optional[datetime]
    actual_ready_at: Optional[datetime]
    delivered_at: Optional[datetime]
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    # New fields for human-in-the-loop workflow
    entry_source: EntrySource
    confirmed_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    customer_address: Optional[str] = None
    location_validated: bool = False

    class Config:
        from_attributes = True


class OrderSummary(BaseModel):
    """Summary stats for order list."""
    total_orders: int
    total_amount: Decimal
    pending_amount: Decimal


class OrderListResponse(BaseModel):
    """Paginated order list response."""
    data: List[OrderResponse]
    pagination: PaginationMeta
    summary: OrderSummary


class BulkUpdateResult(BaseModel):
    """Result of bulk status update."""
    id: UUID
    success: bool
    whatsapp_sent: bool = False
    error: Optional[str] = None


class BulkStatusResponse(BaseModel):
    """Response for bulk status update."""
    updated: int
    failed: int
    results: List[BulkUpdateResult]
