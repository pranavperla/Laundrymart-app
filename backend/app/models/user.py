"""User model - laundry staff/owner accounts."""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, DateTime, JSON, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User role enum."""
    OWNER = "owner"
    STAFF = "staff"


class User(Base):
    """User account for dashboard access."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
    )
    phone: Mapped[str] = mapped_column(String(15), nullable=False)
    name: Mapped[Optional[str]] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.STAFF
    )

    # Permissions
    permissions: Mapped[dict] = mapped_column(
        JSON,
        default=lambda: {
            "can_create_orders": True,
            "can_update_status": True,
            "can_view_payments": False,
            "can_edit_settings": False,
            "can_manage_users": False,
            "can_delete_orders": False,
        },
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    tenant = relationship("Tenant", back_populates="users")

    __table_args__ = (
        # Unique phone per tenant
        {"sqlite_autoincrement": True},
    )

    def __repr__(self) -> str:
        return f"<User {self.phone} ({self.role.value})>"

    def has_permission(self, permission: str) -> bool:
        """Check if user has a specific permission."""
        if self.role == UserRole.OWNER:
            return True
        return self.permissions.get(permission, False)
