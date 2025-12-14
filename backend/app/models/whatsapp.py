"""WhatsApp message model - message logs."""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.core.database import Base


class MessageDirection(str, enum.Enum):
    """Message direction enum."""
    OUTBOUND = "outbound"
    INBOUND = "inbound"


class MessageStatus(str, enum.Enum):
    """Message delivery status enum."""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class WhatsAppMessage(Base):
    """WhatsApp message log entity."""

    __tablename__ = "whatsapp_messages"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("customers.id")
    )
    order_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("orders.id")
    )

    direction: Mapped[MessageDirection] = mapped_column(
        Enum(MessageDirection), nullable=False
    )

    # Content
    template_name: Mapped[Optional[str]] = mapped_column(String(100))
    template_params: Mapped[Optional[dict]] = mapped_column(JSON)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Phone numbers
    from_phone: Mapped[str] = mapped_column(String(15), nullable=False)
    to_phone: Mapped[str] = mapped_column(String(15), nullable=False)

    # Delivery status
    status: Mapped[MessageStatus] = mapped_column(
        Enum(MessageStatus), default=MessageStatus.PENDING
    )
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(255))

    # Error tracking
    error_code: Mapped[Optional[str]] = mapped_column(String(50))
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamps
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )

    # Relationships
    order = relationship("Order", back_populates="messages")

    def __repr__(self) -> str:
        return f"<WhatsAppMessage {self.direction.value} to {self.to_phone}>"
