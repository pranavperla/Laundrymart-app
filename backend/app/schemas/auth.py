"""Authentication schemas."""
from typing import Optional
from pydantic import BaseModel, Field, field_validator
import phonenumbers

from app.schemas.common import UserInfo, TenantInfo


class OTPSendRequest(BaseModel):
    """Request to send OTP."""
    phone: str = Field(..., description="Phone number with country code")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        """Validate and normalize phone number."""
        try:
            # Parse the phone number
            parsed = phonenumbers.parse(v, "IN")  # Default to India
            if not phonenumbers.is_valid_number(parsed):
                raise ValueError("Invalid phone number")
            # Return in E164 format
            return phonenumbers.format_number(
                parsed, phonenumbers.PhoneNumberFormat.E164
            )
        except phonenumbers.NumberParseException:
            raise ValueError("Invalid phone number format")


class OTPVerifyRequest(BaseModel):
    """Request to verify OTP."""
    phone: str = Field(..., description="Phone number")
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit OTP")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        """Validate and normalize phone number."""
        try:
            parsed = phonenumbers.parse(v, "IN")
            return phonenumbers.format_number(
                parsed, phonenumbers.PhoneNumberFormat.E164
            )
        except phonenumbers.NumberParseException:
            raise ValueError("Invalid phone number format")


class TokenResponse(BaseModel):
    """Response with JWT tokens."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Token expiry in seconds")
    user: UserInfo
    tenant: TenantInfo


class RefreshTokenRequest(BaseModel):
    """Request to refresh access token."""
    refresh_token: str
