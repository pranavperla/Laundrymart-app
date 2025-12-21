"""
Admin panel API routes.

Provides endpoints for:
- Laundry (tenant) management
- Configuration hot-reload
- Analytics overview
- System health
"""
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel

from app.core.database import get_db
from app.api.deps import get_current_user, require_owner
from app.models.user import User
from app.models.tenant import Tenant
from app.models.order import Order, OrderStatus
from app.models.customer import Customer
from app.config.loader import ConfigLoader


router = APIRouter()


# ============================================================================
# Schemas
# ============================================================================

class LaundryListItem(BaseModel):
    """Laundry list item response."""
    id: str
    name: str
    phone: str
    is_active: bool
    created_at: datetime
    order_count: int
    customer_count: int
    total_revenue: float

    class Config:
        from_attributes = True


class LaundryDetail(BaseModel):
    """Detailed laundry information."""
    id: str
    name: str
    phone: str
    address: Optional[str] = None
    is_active: bool
    created_at: datetime
    settings: dict
    config: Optional[dict] = None
    stats: dict


class LaundryCreate(BaseModel):
    """Create laundry request."""
    name: str
    phone: str
    address: Optional[str] = None
    owner_name: str
    owner_phone: str


class LaundryUpdate(BaseModel):
    """Update laundry request."""
    name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    is_active: Optional[bool] = None
    settings: Optional[dict] = None


class ConfigReloadResponse(BaseModel):
    """Config reload response."""
    success: bool
    message: str
    laundry_id: str
    reloaded_at: datetime


class SystemHealthResponse(BaseModel):
    """System health response."""
    status: str
    database: str
    redis: str
    celery: str
    uptime_seconds: float


class AnalyticsOverview(BaseModel):
    """Analytics overview for all tenants."""
    total_laundries: int
    active_laundries: int
    total_orders_today: int
    total_revenue_today: float
    pending_confirmations: int
    top_laundries: List[dict]


# ============================================================================
# Laundry Management
# ============================================================================

@router.get("/laundries", response_model=List[LaundryListItem])
async def list_laundries(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_owner),
):
    """List all laundries with basic stats."""
    # Build query
    query = select(Tenant)

    if is_active is not None:
        query = query.where(Tenant.is_active == is_active)

    if search:
        query = query.where(
            Tenant.name.ilike(f"%{search}%") |
            Tenant.phone.ilike(f"%{search}%")
        )

    query = query.offset(skip).limit(limit).order_by(Tenant.created_at.desc())

    result = await db.execute(query)
    tenants = result.scalars().all()

    # Get stats for each tenant
    laundries = []
    for tenant in tenants:
        # Get order count and revenue
        order_stats = await db.execute(
            select(
                func.count(Order.id),
                func.coalesce(func.sum(Order.total_amount), 0)
            ).where(Order.tenant_id == tenant.id)
        )
        order_count, revenue = order_stats.first()

        # Get customer count
        customer_count = await db.execute(
            select(func.count(Customer.id)).where(Customer.tenant_id == tenant.id)
        )

        laundries.append(LaundryListItem(
            id=str(tenant.id),
            name=tenant.name,
            phone=tenant.phone,
            is_active=tenant.is_active,
            created_at=tenant.created_at,
            order_count=order_count or 0,
            customer_count=customer_count.scalar() or 0,
            total_revenue=float(revenue or 0),
        ))

    return laundries


@router.get("/laundries/{laundry_id}", response_model=LaundryDetail)
async def get_laundry(
    laundry_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_owner),
):
    """Get detailed laundry information."""
    result = await db.execute(
        select(Tenant).where(Tenant.id == laundry_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Laundry not found"
        )

    # Get stats
    today = datetime.utcnow().date()
    start_of_today = datetime.combine(today, datetime.min.time())

    # Today's stats
    today_stats = await db.execute(
        select(
            func.count(Order.id),
            func.coalesce(func.sum(Order.total_amount), 0)
        ).where(
            and_(
                Order.tenant_id == tenant.id,
                Order.created_at >= start_of_today,
            )
        )
    )
    today_orders, today_revenue = today_stats.first()

    # This month's stats
    start_of_month = datetime(today.year, today.month, 1)
    month_stats = await db.execute(
        select(
            func.count(Order.id),
            func.coalesce(func.sum(Order.total_amount), 0)
        ).where(
            and_(
                Order.tenant_id == tenant.id,
                Order.created_at >= start_of_month,
            )
        )
    )
    month_orders, month_revenue = month_stats.first()

    # Try to load YAML config
    config_data = None
    try:
        loader = ConfigLoader()
        config = loader.get_config(str(tenant.id))
        if config.laundry_id != "default":
            config_data = config.model_dump(mode="json")
    except Exception:
        pass

    return LaundryDetail(
        id=str(tenant.id),
        name=tenant.name,
        phone=tenant.phone,
        address=tenant.settings.get("address") if tenant.settings else None,
        is_active=tenant.is_active,
        created_at=tenant.created_at,
        settings=tenant.settings or {},
        config=config_data,
        stats={
            "today": {
                "orders": today_orders or 0,
                "revenue": float(today_revenue or 0),
            },
            "month": {
                "orders": month_orders or 0,
                "revenue": float(month_revenue or 0),
            },
        },
    )


@router.post("/laundries", response_model=LaundryDetail)
async def create_laundry(
    data: LaundryCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_owner),
):
    """Create a new laundry tenant."""
    # Check if phone already exists
    existing = await db.execute(
        select(Tenant).where(Tenant.phone == data.phone)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A laundry with this phone already exists"
        )

    # Create tenant
    tenant = Tenant(
        name=data.name,
        phone=data.phone,
        is_active=True,
        settings={
            "address": data.address,
            "owner_name": data.owner_name,
            "owner_phone": data.owner_phone,
            "auto_send_whatsapp": True,
        },
    )

    db.add(tenant)
    await db.commit()
    await db.refresh(tenant)

    # Create owner user
    owner = User(
        tenant_id=tenant.id,
        phone=data.owner_phone,
        name=data.owner_name,
        role="owner",
        is_active=True,
    )
    db.add(owner)
    await db.commit()

    return LaundryDetail(
        id=str(tenant.id),
        name=tenant.name,
        phone=tenant.phone,
        address=data.address,
        is_active=tenant.is_active,
        created_at=tenant.created_at,
        settings=tenant.settings,
        config=None,
        stats={"today": {"orders": 0, "revenue": 0}, "month": {"orders": 0, "revenue": 0}},
    )


@router.patch("/laundries/{laundry_id}", response_model=LaundryDetail)
async def update_laundry(
    laundry_id: UUID,
    data: LaundryUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_owner),
):
    """Update laundry settings."""
    result = await db.execute(
        select(Tenant).where(Tenant.id == laundry_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Laundry not found"
        )

    # Update fields
    if data.name is not None:
        tenant.name = data.name
    if data.phone is not None:
        tenant.phone = data.phone
    if data.is_active is not None:
        tenant.is_active = data.is_active
    if data.settings is not None:
        tenant.settings = {**(tenant.settings or {}), **data.settings}
    if data.address is not None:
        if not tenant.settings:
            tenant.settings = {}
        tenant.settings["address"] = data.address

    await db.commit()
    await db.refresh(tenant)

    return await get_laundry(laundry_id, db, user)


# ============================================================================
# Configuration Hot-Reload
# ============================================================================

@router.post("/config/reload/{laundry_id}", response_model=ConfigReloadResponse)
async def reload_config(
    laundry_id: str,
    user: User = Depends(require_owner),
):
    """
    Reload configuration for a specific laundry.

    This clears the cache and forces a fresh read from the YAML config file.
    """
    try:
        loader = ConfigLoader()
        loader.reload_config(laundry_id)

        # Verify config loads correctly
        config = loader.get_config(laundry_id)

        return ConfigReloadResponse(
            success=True,
            message=f"Configuration reloaded successfully for {config.name}",
            laundry_id=laundry_id,
            reloaded_at=datetime.utcnow(),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reload config: {str(e)}"
        )


@router.post("/config/reload-all")
async def reload_all_configs(
    user: User = Depends(require_owner),
):
    """Reload all laundry configurations."""
    try:
        loader = ConfigLoader()
        configs = loader.list_available_configs()

        reloaded = []
        errors = []

        for config_id in configs:
            try:
                loader.reload_config(config_id)
                reloaded.append(config_id)
            except Exception as e:
                errors.append({"id": config_id, "error": str(e)})

        return {
            "success": len(errors) == 0,
            "reloaded": reloaded,
            "errors": errors,
            "reloaded_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reload configs: {str(e)}"
        )


@router.get("/config/list")
async def list_configs(
    user: User = Depends(require_owner),
):
    """List all available YAML configurations."""
    try:
        loader = ConfigLoader()
        configs = loader.list_available_configs()

        config_list = []
        for config_id in configs:
            try:
                config = loader.get_config(config_id)
                config_list.append({
                    "id": config_id,
                    "name": config.name,
                    "phone": config.phone,
                    "is_active": config.is_active,
                })
            except Exception as e:
                config_list.append({
                    "id": config_id,
                    "error": str(e),
                })

        return {"configs": config_list}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list configs: {str(e)}"
        )


# ============================================================================
# Analytics Overview
# ============================================================================

@router.get("/analytics/overview", response_model=AnalyticsOverview)
async def get_analytics_overview(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_owner),
):
    """Get system-wide analytics overview."""
    today = datetime.utcnow().date()
    start_of_today = datetime.combine(today, datetime.min.time())

    # Total and active laundries
    total_laundries = await db.execute(
        select(func.count(Tenant.id))
    )
    active_laundries = await db.execute(
        select(func.count(Tenant.id)).where(Tenant.is_active == True)
    )

    # Today's orders and revenue
    today_stats = await db.execute(
        select(
            func.count(Order.id),
            func.coalesce(func.sum(Order.total_amount), 0)
        ).where(Order.created_at >= start_of_today)
    )
    orders_today, revenue_today = today_stats.first()

    # Pending confirmations
    pending = await db.execute(
        select(func.count(Order.id)).where(
            Order.status == OrderStatus.PENDING_CONFIRMATION
        )
    )

    # Top laundries by revenue today
    top_laundries_result = await db.execute(
        select(
            Tenant.id,
            Tenant.name,
            func.count(Order.id).label("orders"),
            func.coalesce(func.sum(Order.total_amount), 0).label("revenue")
        ).join(Order, Order.tenant_id == Tenant.id)
        .where(Order.created_at >= start_of_today)
        .group_by(Tenant.id, Tenant.name)
        .order_by(func.sum(Order.total_amount).desc())
        .limit(5)
    )

    top_laundries = [
        {
            "id": str(row.id),
            "name": row.name,
            "orders": row.orders,
            "revenue": float(row.revenue),
        }
        for row in top_laundries_result.fetchall()
    ]

    return AnalyticsOverview(
        total_laundries=total_laundries.scalar() or 0,
        active_laundries=active_laundries.scalar() or 0,
        total_orders_today=orders_today or 0,
        total_revenue_today=float(revenue_today or 0),
        pending_confirmations=pending.scalar() or 0,
        top_laundries=top_laundries,
    )


# ============================================================================
# System Health
# ============================================================================

@router.get("/health", response_model=SystemHealthResponse)
async def get_system_health(
    db: AsyncSession = Depends(get_db),
):
    """Get system health status."""
    import time
    start_time = getattr(get_system_health, "_start_time", None)
    if not start_time:
        get_system_health._start_time = time.time()
        start_time = get_system_health._start_time

    uptime = time.time() - start_time

    # Check database
    try:
        await db.execute(select(func.now()))
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"

    # Check Redis (simplified)
    try:
        import redis
        r = redis.from_url("redis://localhost:6379/0")
        r.ping()
        redis_status = "healthy"
    except Exception:
        redis_status = "unknown"

    # Check Celery (simplified)
    try:
        from app.core.celery_app import celery_app
        celery_status = "configured"
    except Exception:
        celery_status = "not_configured"

    return SystemHealthResponse(
        status="healthy" if db_status == "healthy" else "degraded",
        database=db_status,
        redis=redis_status,
        celery=celery_status,
        uptime_seconds=uptime,
    )
