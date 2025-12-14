"""Customer schemas."""
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

from app.schemas.common import PaginationMeta


class CustomerCreate(BaseModel):
    """Request to create a customer."""
    phone: str
    name: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = None
    tags: Optional[List[str]] = None

    @field_validator("phone")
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


class CustomerUpdate(BaseModel):
    """Request to update a customer."""
    name: Optional[str] = Field(None, max_length=255)
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class CustomerResponse(BaseModel):
    """Customer response."""
    id: UUID
    phone: str
    name: Optional[str]
    total_orders: int
    total_spent: Decimal
    outstanding: Decimal
    tags: Optional[List[str]]
    first_order_at: Optional[datetime]
    last_order_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

    @property
    def is_repeat(self) -> bool:
        return self.total_orders > 1


class CustomerListResponse(BaseModel):
    """Paginated customer list response."""
    data: List[CustomerResponse]
    pagination: PaginationMeta


class RecentOrder(BaseModel):
    """Brief order info for customer detail."""
    display_id: str
    status: str
    amount: Decimal
    created_at: datetime


class CustomerDetailResponse(CustomerResponse):
    """Detailed customer response with recent orders."""
    recent_orders: List[RecentOrder] = []
