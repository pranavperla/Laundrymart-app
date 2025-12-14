"""Customer management routes."""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_tenant
from app.models.user import User
from app.models.tenant import Tenant
from app.models.customer import Customer
from app.models.order import Order
from app.schemas.customer import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
    CustomerListResponse,
    CustomerDetailResponse,
    RecentOrder,
)
from app.schemas.common import PaginationMeta


router = APIRouter()


@router.get("", response_model=CustomerListResponse)
async def list_customers(
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """List all customers with pagination."""
    query = select(Customer).where(Customer.tenant_id == tenant.id)

    if search:
        search_term = f"%{search}%"
        query = query.where(
            or_(
                Customer.name.ilike(search_term),
                Customer.phone.like(search_term),
            )
        )

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Paginate
    offset = (page - 1) * limit
    query = query.order_by(Customer.last_order_at.desc().nullsfirst()).offset(offset).limit(limit)

    result = await db.execute(query)
    customers = result.scalars().all()

    return CustomerListResponse(
        data=[CustomerResponse.model_validate(c) for c in customers],
        pagination=PaginationMeta(
            page=page,
            limit=limit,
            total=total,
            pages=(total + limit - 1) // limit if total > 0 else 0,
        ),
    )


@router.get("/phone/{phone}", response_model=CustomerDetailResponse)
async def get_customer_by_phone(
    phone: str,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Get customer by phone number."""
    # Normalize phone
    import phonenumbers
    try:
        parsed = phonenumbers.parse(phone, "IN")
        normalized_phone = phonenumbers.format_number(
            parsed, phonenumbers.PhoneNumberFormat.E164
        )
    except phonenumbers.NumberParseException:
        normalized_phone = phone

    result = await db.execute(
        select(Customer).where(
            and_(
                Customer.tenant_id == tenant.id,
                Customer.phone == normalized_phone,
            )
        )
    )
    customer = result.scalar_one_or_none()

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )

    # Get recent orders
    orders_result = await db.execute(
        select(Order).where(Order.customer_id == customer.id)
        .order_by(Order.created_at.desc())
        .limit(5)
    )
    orders = orders_result.scalars().all()

    recent_orders = [
        RecentOrder(
            display_id=f"#{o.order_number:04d}",
            status=o.status.value,
            amount=o.total_amount,
            created_at=o.created_at,
        )
        for o in orders
    ]

    return CustomerDetailResponse(
        id=customer.id,
        phone=customer.phone,
        name=customer.name,
        total_orders=customer.total_orders,
        total_spent=customer.total_spent,
        outstanding=customer.outstanding,
        tags=customer.tags,
        first_order_at=customer.first_order_at,
        last_order_at=customer.last_order_at,
        created_at=customer.created_at,
        recent_orders=recent_orders,
    )


@router.get("/{customer_id}", response_model=CustomerDetailResponse)
async def get_customer(
    customer_id: UUID,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Get customer details."""
    result = await db.execute(
        select(Customer).where(
            and_(
                Customer.id == customer_id,
                Customer.tenant_id == tenant.id,
            )
        )
    )
    customer = result.scalar_one_or_none()

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )

    # Get recent orders
    orders_result = await db.execute(
        select(Order).where(Order.customer_id == customer.id)
        .order_by(Order.created_at.desc())
        .limit(5)
    )
    orders = orders_result.scalars().all()

    recent_orders = [
        RecentOrder(
            display_id=f"#{o.order_number:04d}",
            status=o.status.value,
            amount=o.total_amount,
            created_at=o.created_at,
        )
        for o in orders
    ]

    return CustomerDetailResponse(
        id=customer.id,
        phone=customer.phone,
        name=customer.name,
        total_orders=customer.total_orders,
        total_spent=customer.total_spent,
        outstanding=customer.outstanding,
        tags=customer.tags,
        first_order_at=customer.first_order_at,
        last_order_at=customer.last_order_at,
        created_at=customer.created_at,
        recent_orders=recent_orders,
    )


@router.patch("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: UUID,
    request: CustomerUpdate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Update customer details."""
    result = await db.execute(
        select(Customer).where(
            and_(
                Customer.id == customer_id,
                Customer.tenant_id == tenant.id,
            )
        )
    )
    customer = result.scalar_one_or_none()

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )

    if request.name is not None:
        customer.name = request.name
    if request.notes is not None:
        customer.notes = request.notes
    if request.tags is not None:
        customer.tags = request.tags

    await db.commit()
    await db.refresh(customer)

    return CustomerResponse.model_validate(customer)


@router.get("/{customer_id}/orders")
async def get_customer_orders(
    customer_id: UUID,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Get all orders for a customer."""
    # Verify customer belongs to tenant
    result = await db.execute(
        select(Customer).where(
            and_(
                Customer.id == customer_id,
                Customer.tenant_id == tenant.id,
            )
        )
    )
    customer = result.scalar_one_or_none()

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found",
        )

    # Get orders
    query = select(Order).where(Order.customer_id == customer_id)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    offset = (page - 1) * limit
    query = query.order_by(Order.created_at.desc()).offset(offset).limit(limit)

    result = await db.execute(query)
    orders = result.scalars().all()

    return {
        "data": [
            {
                "id": o.id,
                "display_id": f"#{o.order_number:04d}",
                "items": o.items,
                "total_amount": float(o.total_amount),
                "status": o.status.value,
                "payment_status": o.payment_status.value,
                "created_at": o.created_at,
            }
            for o in orders
        ],
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total,
            "pages": (total + limit - 1) // limit if total > 0 else 0,
        },
    }
