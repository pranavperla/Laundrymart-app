"""Order model - core order entity."""
import uuid
from datetime import datetime
from typing import Optional
from decimal import Decimal
from sqlalchemy import (
    String, Text, Integer, Numeric, Boolean, DateTime,
    ForeignKey, Enum, JSON, Computed
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.core.database import Base


class OrderStatus(str, enum.Enum):
    """Order status enum."""
    PENDING_CONFIRMATION = "pending_confirmation"  # Awaiting owner approval
    RECEIVED = "received"  # Owner confirmed, processing starts
    WASHING = "washing"
    IRONING = "ironing"
    READY = "ready"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REJECTED = "rejected"  # Owner rejected the order


class EntrySource(str, enum.Enum):
    """How the order was created."""
    WALK_IN = "walk_in"  # Customer at shop - owner present
    PHONE_CALL = "phone_call"  # Phone order - owner present
    WHATSAPP = "whatsapp"  # WhatsApp - needs owner confirmation
    DASHBOARD = "dashboard"  # Owner created via dashboard


class PaymentStatus(str, enum.Enum):
    """Payment status enum."""
    PENDING = "pending"
    PAID_UPI = "paid_upi"
    PAID_CASH = "paid_cash"
    PARTIAL = "partial"


class ServiceType(str, enum.Enum):
    """Service type enum."""
    WASH_IRON = "wash_iron"
    IRON_ONLY = "iron_only"
    DRY_CLEAN = "dry_clean"


class Order(Base):
    """Order entity."""

    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False
    )

    # Order number (auto-generated per tenant)
    order_number: Mapped[int] = mapped_column(Integer, nullable=False)

    # Items as JSON array
    items: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
        comment='[{"name": "Shirt", "qty": 3, "price": 30, "total": 90}]'
    )

    # Pricing
    subtotal: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    # Status
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus), default=OrderStatus.RECEIVED
    )
    payment_status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus), default=PaymentStatus.PENDING
    )

    # Service details
    service_type: Mapped[ServiceType] = mapped_column(
        Enum(ServiceType), default=ServiceType.WASH_IRON
    )
    pickup_delivery: Mapped[bool] = mapped_column(Boolean, default=False)

    # Entry source and confirmation tracking
    entry_source: Mapped[EntrySource] = mapped_column(
        Enum(EntrySource), default=EntrySource.DASHBOARD
    )
    owner_notified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    owner_response_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(500))

    # Location (for pickup/delivery orders)
    customer_address: Mapped[Optional[str]] = mapped_column(Text)
    customer_location_pin: Mapped[Optional[str]] = mapped_column(String(500))  # GPS coords or map link
    location_validated: Mapped[bool] = mapped_column(Boolean, default=False)  # Owner approved location

    # Dates
    expected_ready_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    actual_ready_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    # Notes
    notes: Mapped[Optional[str]] = mapped_column(Text)
    internal_notes: Mapped[Optional[str]] = mapped_column(Text)

    # Metadata
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    tenant = relationship("Tenant", back_populates="orders")
    customer = relationship("Customer", back_populates="orders")
    status_logs = relationship("OrderStatusLog", back_populates="order", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="order", cascade="all, delete-orphan")
    messages = relationship("WhatsAppMessage", back_populates="order")

    def __repr__(self) -> str:
        return f"<Order #{self.order_number}>"

    @property
    def display_id(self) -> str:
        """Return formatted order ID."""
        return f"#{self.order_number:04d}"

    @property
    def item_count(self) -> int:
        """Total number of items."""
        return sum(item.get("qty", 0) for item in self.items)

    @property
    def is_paid(self) -> bool:
        """Check if order is fully paid."""
        return self.payment_status in (PaymentStatus.PAID_UPI, PaymentStatus.PAID_CASH)


class OrderStatusLog(Base):
    """Audit trail for order status changes."""

    __tablename__ = "order_status_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
    )

    old_status: Mapped[Optional[OrderStatus]] = mapped_column(Enum(OrderStatus))
    new_status: Mapped[OrderStatus] = mapped_column(Enum(OrderStatus), nullable=False)

    changed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id")
    )
    notes: Mapped[Optional[str]] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    # Relationships
    order = relationship("Order", back_populates="status_logs")

    def __repr__(self) -> str:
        return f"<StatusLog {self.old_status} -> {self.new_status}>"
