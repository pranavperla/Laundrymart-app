"""Payment schemas."""
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, Field

from app.models.payment import PaymentMethod


class PaymentCreate(BaseModel):
    """Request to record a payment."""
    order_id: UUID
    amount: Decimal = Field(..., ge=0)
    method: PaymentMethod
    notes: Optional[str] = None


class MarkPaidRequest(BaseModel):
    """Request to mark order as paid."""
    method: PaymentMethod = PaymentMethod.CASH
    amount: Optional[Decimal] = None  # Uses order amount if not specified
    notes: Optional[str] = None


class UPILinkRequest(BaseModel):
    """Request to generate UPI link."""
    order_id: UUID
    amount: Optional[Decimal] = None  # Uses order amount if not specified


class UPILinkResponse(BaseModel):
    """Response with UPI payment link."""
    upi_link: str
    qr_code: Optional[str] = None  # Base64 QR code image
    amount: Decimal
    order_display_id: str
    expires_at: Optional[datetime] = None


class PendingPaymentItem(BaseModel):
    """Single pending payment item."""
    order_id: UUID
    display_id: str
    customer_name: Optional[str]
    customer_phone: str
    amount: Decimal
    order_status: str
    days_pending: int
    created_at: datetime


class PendingPaymentsResponse(BaseModel):
    """List of pending payments."""
    data: List[PendingPaymentItem]
    total_pending: Decimal
    count: int
