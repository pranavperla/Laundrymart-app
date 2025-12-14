"""Common schema definitions."""
from typing import TypeVar, Generic, Optional, List, Any
from pydantic import BaseModel, Field
from uuid import UUID


class PaginationParams(BaseModel):
    """Pagination query parameters."""
    page: int = Field(default=1, ge=1, description="Page number")
    limit: int = Field(default=20, ge=1, le=100, description="Items per page")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit


class PaginationMeta(BaseModel):
    """Pagination metadata."""
    page: int
    limit: int
    total: int
    pages: int


T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""
    data: List[T]
    pagination: PaginationMeta


class MessageResponse(BaseModel):
    """Simple message response."""
    success: bool = True
    message: str


class ErrorResponse(BaseModel):
    """Error response format."""
    error: str
    message: str
    details: Optional[dict] = None


class UserInfo(BaseModel):
    """Minimal user info for responses."""
    id: UUID
    name: Optional[str]
    phone: str
    role: str

    class Config:
        from_attributes = True


class TenantInfo(BaseModel):
    """Minimal tenant info for responses."""
    id: UUID
    name: str
    phone: str

    class Config:
        from_attributes = True
