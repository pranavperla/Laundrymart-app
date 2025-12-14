"""Tenant model - represents a laundry business."""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Boolean, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Tenant(Base):
    """Laundry business entity (multi-tenant)."""

    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(15), unique=True, nullable=False)
    whatsapp_phone: Mapped[Optional[str]] = mapped_column(String(15))
    address: Mapped[Optional[str]] = mapped_column(Text)
    city: Mapped[str] = mapped_column(String(100), default="Bangalore")
    upi_id: Mapped[Optional[str]] = mapped_column(String(255))

    # Settings as JSON for flexibility
    settings: Mapped[dict] = mapped_column(
        JSON,
        default=lambda: {
            "working_hours": {"open": "08:00", "close": "21:00"},
            "default_ready_hours": 24,
            "auto_send_whatsapp": True,
            "currency": "INR",
            # Owner responsiveness settings
            "owner_response_timeout_minutes": 15,  # Time before sending "checking availability"
            "escalation_enabled": True,
            "escalation_sms_after_minutes": 30,  # Escalate via SMS if no response
        },
    )

    # Price list
    price_list: Mapped[list] = mapped_column(
        JSON,
        default=lambda: [
            {"item": "Shirt (Wash & Iron)", "price": 30},
            {"item": "Shirt (Iron only)", "price": 15},
            {"item": "Pant (Wash & Iron)", "price": 40},
            {"item": "Pant (Iron only)", "price": 20},
            {"item": "Saree", "price": 80},
            {"item": "Bedsheet (Single)", "price": 50},
            {"item": "Bedsheet (Double)", "price": 80},
            {"item": "Blanket", "price": 150},
            {"item": "Curtain (per panel)", "price": 100},
        ],
    )

    # WhatsApp message templates
    message_templates: Mapped[dict] = mapped_column(JSON, default=dict)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    customers = relationship("Customer", back_populates="tenant", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="tenant", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Tenant {self.name}>"
