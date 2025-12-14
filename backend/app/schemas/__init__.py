"""Pydantic schemas for request/response validation."""
from app.schemas.auth import (
    OTPSendRequest,
    OTPVerifyRequest,
    TokenResponse,
    RefreshTokenRequest,
)
from app.schemas.order import (
    OrderCreate,
    OrderUpdate,
    OrderStatusUpdate,
    OrderResponse,
    OrderListResponse,
    BulkStatusUpdate,
)
from app.schemas.customer import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    CustomerListResponse,
)
from app.schemas.payment import (
    PaymentCreate,
    MarkPaidRequest,
    UPILinkResponse,
    PendingPaymentsResponse,
)
from app.schemas.common import (
    PaginationParams,
    PaginatedResponse,
    MessageResponse,
    ErrorResponse,
)

__all__ = [
    # Auth
    "OTPSendRequest",
    "OTPVerifyRequest",
    "TokenResponse",
    "RefreshTokenRequest",
    # Order
    "OrderCreate",
    "OrderUpdate",
    "OrderStatusUpdate",
    "OrderResponse",
    "OrderListResponse",
    "BulkStatusUpdate",
    # Customer
    "CustomerCreate",
    "CustomerUpdate",
    "CustomerResponse",
    "CustomerListResponse",
    # Payment
    "PaymentCreate",
    "MarkPaidRequest",
    "UPILinkResponse",
    "PendingPaymentsResponse",
    # Common
    "PaginationParams",
    "PaginatedResponse",
    "MessageResponse",
    "ErrorResponse",
]
