"""Customer model - end customers of the laundry."""
import uuid
from datetime import datetime
from typing import Optional
from decimal import Decimal
from sqlalchemy import String, Text, Integer, Numeric, DateTime, ForeignKey, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Customer(Base):
    """End customer entity."""

    __tablename__ = "customers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    phone: Mapped[str] = mapped_column(String(15), nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255))

    # Stats (computed via triggers or service)
    total_orders: Mapped[int] = mapped_column(Integer, default=0)
    total_spent: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    outstanding: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    # Metadata
    notes: Mapped[Optional[str]] = mapped_column(Text)
    tags: Mapped[Optional[list]] = mapped_column(ARRAY(String(50)), default=list)

    # Timestamps
    first_order_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_order_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    tenant = relationship("Tenant", back_populates="customers")
    orders = relationship("Order", back_populates="customer")

    __table_args__ = (
        # Unique constraint: phone + tenant
        {"sqlite_autoincrement": True},
    )

    def __repr__(self) -> str:
        return f"<Customer {self.name or self.phone}>"

    @property
    def display_name(self) -> str:
        """Return name or phone for display."""
        return self.name or self.phone

    @property
    def is_repeat_customer(self) -> bool:
        """Check if customer has more than one order."""
        return self.total_orders > 1
