"""Authentication routes."""
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.core.database import get_db
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, generate_otp, decode_token
from app.models.user import User, UserRole
from app.models.tenant import Tenant
from app.models.otp import OTPRequest
from app.schemas.auth import (
    OTPSendRequest,
    OTPVerifyRequest,
    TokenResponse,
    RefreshTokenRequest,
)
from app.schemas.common import MessageResponse, UserInfo, TenantInfo


router = APIRouter()


@router.post("/otp/send", response_model=MessageResponse)
async def send_otp(
    request: OTPSendRequest,
    db: AsyncSession = Depends(get_db),
):
    """Send OTP to phone number for authentication."""
    phone = request.phone

    # Check rate limiting (max 3 OTPs per 5 minutes)
    five_mins_ago = datetime.utcnow() - timedelta(minutes=5)
    result = await db.execute(
        select(OTPRequest).where(
            and_(
                OTPRequest.phone == phone,
                OTPRequest.created_at > five_mins_ago,
            )
        )
    )
    recent_requests = result.scalars().all()

    if len(recent_requests) >= settings.RATE_LIMIT_OTP:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many OTP requests. Try again in 5 minutes.",
        )

    # Generate OTP
    otp_code = generate_otp(settings.OTP_LENGTH)
    expires_at = datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)

    # Save OTP request
    otp_request = OTPRequest(
        phone=phone,
        otp_code=otp_code,
        expires_at=expires_at,
    )
    db.add(otp_request)
    await db.commit()

    # TODO: Send OTP via SMS/WhatsApp
    # For development, log the OTP
    print(f"[DEV] OTP for {phone}: {otp_code}")

    return MessageResponse(
        success=True,
        message="OTP sent successfully",
    )


@router.post("/otp/verify", response_model=TokenResponse)
async def verify_otp(
    request: OTPVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify OTP and return JWT tokens."""
    phone = request.phone

    # Find valid OTP
    result = await db.execute(
        select(OTPRequest).where(
            and_(
                OTPRequest.phone == phone,
                OTPRequest.is_used == False,
                OTPRequest.expires_at > datetime.utcnow(),
            )
        ).order_by(OTPRequest.created_at.desc())
    )
    otp_request = result.scalar_one_or_none()

    if not otp_request:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No valid OTP found. Please request a new OTP.",
        )

    # Check attempts
    if otp_request.attempts >= 3:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Too many failed attempts. Please request a new OTP.",
        )

    # Verify OTP
    if otp_request.otp_code != request.otp:
        otp_request.attempts += 1
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid OTP",
        )

    # Mark OTP as used
    otp_request.is_used = True
    await db.commit()

    # Find or create user and tenant
    result = await db.execute(
        select(User).where(User.phone == phone)
    )
    user = result.scalar_one_or_none()

    if not user:
        # First time login - create tenant and owner
        tenant = Tenant(
            name=f"My Laundry",  # Default name, can update later
            phone=phone,
            whatsapp_phone=phone,
        )
        db.add(tenant)
        await db.flush()

        user = User(
            tenant_id=tenant.id,
            phone=phone,
            role=UserRole.OWNER,
            permissions={
                "can_create_orders": True,
                "can_update_status": True,
                "can_view_payments": True,
                "can_edit_settings": True,
                "can_manage_users": True,
                "can_delete_orders": True,
            },
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        await db.refresh(tenant)
    else:
        # Get existing tenant
        result = await db.execute(
            select(Tenant).where(Tenant.id == user.tenant_id)
        )
        tenant = result.scalar_one()

    # Update last login
    user.last_login_at = datetime.utcnow()
    await db.commit()

    # Generate tokens
    token_data = {
        "sub": str(user.id),
        "tenant_id": str(tenant.id),
        "role": user.role.value,
    }
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserInfo(
            id=user.id,
            name=user.name,
            phone=user.phone,
            role=user.role.value,
        ),
        tenant=TenantInfo(
            id=tenant.id,
            name=tenant.name,
            phone=tenant.phone,
        ),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Refresh access token using refresh token."""
    payload = decode_token(request.refresh_token)

    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user_id = payload.get("sub")
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_active == True)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    result = await db.execute(
        select(Tenant).where(Tenant.id == user.tenant_id)
    )
    tenant = result.scalar_one()

    # Generate new tokens
    token_data = {
        "sub": str(user.id),
        "tenant_id": str(tenant.id),
        "role": user.role.value,
    }
    access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserInfo(
            id=user.id,
            name=user.name,
            phone=user.phone,
            role=user.role.value,
        ),
        tenant=TenantInfo(
            id=tenant.id,
            name=tenant.name,
            phone=tenant.phone,
        ),
    )
