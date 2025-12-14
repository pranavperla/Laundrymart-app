"""Settings management routes."""
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_tenant, require_owner
from app.models.user import User
from app.models.tenant import Tenant


router = APIRouter()


class TenantSettings(BaseModel):
    """Tenant settings response."""
    tenant: dict
    settings: dict
    price_list: list
    message_templates: dict


class SettingsUpdate(BaseModel):
    """Settings update request."""
    name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    upi_id: Optional[str] = None
    settings: Optional[dict] = None
    price_list: Optional[list] = None
    message_templates: Optional[dict] = None


@router.get("", response_model=TenantSettings)
async def get_settings(
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
):
    """Get tenant settings."""
    return TenantSettings(
        tenant={
            "id": str(tenant.id),
            "name": tenant.name,
            "phone": tenant.phone,
            "whatsapp_phone": tenant.whatsapp_phone,
            "address": tenant.address,
            "city": tenant.city,
            "upi_id": tenant.upi_id,
        },
        settings=tenant.settings,
        price_list=tenant.price_list,
        message_templates=tenant.message_templates,
    )


@router.patch("", response_model=TenantSettings)
async def update_settings(
    request: SettingsUpdate,
    user: User = Depends(require_owner),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Update tenant settings (owner only)."""
    if request.name is not None:
        tenant.name = request.name
    if request.phone is not None:
        tenant.phone = request.phone
    if request.address is not None:
        tenant.address = request.address
    if request.upi_id is not None:
        tenant.upi_id = request.upi_id
    if request.settings is not None:
        tenant.settings = {**tenant.settings, **request.settings}
    if request.price_list is not None:
        tenant.price_list = request.price_list
    if request.message_templates is not None:
        tenant.message_templates = {**tenant.message_templates, **request.message_templates}

    await db.commit()
    await db.refresh(tenant)

    return TenantSettings(
        tenant={
            "id": str(tenant.id),
            "name": tenant.name,
            "phone": tenant.phone,
            "whatsapp_phone": tenant.whatsapp_phone,
            "address": tenant.address,
            "city": tenant.city,
            "upi_id": tenant.upi_id,
        },
        settings=tenant.settings,
        price_list=tenant.price_list,
        message_templates=tenant.message_templates,
    )
