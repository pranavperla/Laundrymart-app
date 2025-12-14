"""Order management routes."""
from typing import Optional
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_tenant
from app.models.user import User
from app.models.tenant import Tenant
from app.models.customer import Customer
from app.models.order import Order, OrderStatus, PaymentStatus, OrderStatusLog
from app.schemas.order import (
    OrderCreate,
    OrderUpdate,
    OrderStatusUpdate,
    OrderResponse,
    OrderListResponse,
    OrderSummary,
    BulkStatusUpdate,
    BulkStatusResponse,
    BulkUpdateResult,
    CustomerBrief,
    OrderItem,
)
from app.schemas.common import PaginationMeta


router = APIRouter()


def get_date_filter(date_filter: str):
    """Convert date filter string to datetime range."""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    if date_filter == "today":
        return today, today + timedelta(days=1)
    elif date_filter == "yesterday":
        return today - timedelta(days=1), today
    elif date_filter == "this_week":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=7)
    elif date_filter == "this_month":
        start = today.replace(day=1)
        next_month = (start + timedelta(days=32)).replace(day=1)
        return start, next_month
    else:
        # Try to parse as date
        try:
            date = datetime.strptime(date_filter, "%Y-%m-%d")
            return date, date + timedelta(days=1)
        except ValueError:
            return None, None


@router.get("", response_model=OrderListResponse)
async def list_orders(
    status: Optional[OrderStatus] = None,
    payment: Optional[str] = None,
    date: Optional[str] = Query(None, description="today, yesterday, this_week, or YYYY-MM-DD"),
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """List orders with filters and pagination."""
    # Base query
    query = select(Order).where(Order.tenant_id == tenant.id)

    # Status filter
    if status:
        query = query.where(Order.status == status)

    # Payment filter
    if payment == "pending":
        query = query.where(Order.payment_status == PaymentStatus.PENDING)
    elif payment == "paid":
        query = query.where(Order.payment_status.in_([PaymentStatus.PAID_UPI, PaymentStatus.PAID_CASH]))

    # Date filter
    if date:
        start_date, end_date = get_date_filter(date)
        if start_date and end_date:
            query = query.where(
                and_(
                    Order.created_at >= start_date,
                    Order.created_at < end_date,
                )
            )

    # Search filter
    if search:
        # Search in order number, customer name, or phone
        search_term = f"%{search}%"
        query = query.join(Customer).where(
            or_(
                Order.order_number.cast(str).like(search_term),
                Customer.name.ilike(search_term),
                Customer.phone.like(search_term),
            )
        )

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Get summary
    summary_query = select(
        func.sum(Order.total_amount).label("total_amount"),
        func.sum(
            func.case(
                (Order.payment_status == PaymentStatus.PENDING, Order.total_amount),
                else_=0
            )
        ).label("pending_amount"),
    ).where(Order.tenant_id == tenant.id)

    if date:
        start_date, end_date = get_date_filter(date)
        if start_date and end_date:
            summary_query = summary_query.where(
                and_(
                    Order.created_at >= start_date,
                    Order.created_at < end_date,
                )
            )

    summary_result = await db.execute(summary_query)
    summary_row = summary_result.one()

    # Paginate
    offset = (page - 1) * limit
    query = query.order_by(Order.created_at.desc()).offset(offset).limit(limit)

    # Execute with eager loading
    result = await db.execute(query)
    orders = result.scalars().all()

    # Load customers
    order_responses = []
    for order in orders:
        customer_result = await db.execute(
            select(Customer).where(Customer.id == order.customer_id)
        )
        customer = customer_result.scalar_one()

        order_responses.append(OrderResponse(
            id=order.id,
            order_number=order.order_number,
            display_id=f"#{order.order_number:04d}",
            customer=CustomerBrief(
                id=customer.id,
                name=customer.name,
                phone=customer.phone,
                total_orders=customer.total_orders,
            ),
            items=[OrderItem(**item) for item in order.items],
            subtotal=order.subtotal,
            discount=order.discount,
            total_amount=order.total_amount,
            status=order.status,
            payment_status=order.payment_status,
            service_type=order.service_type,
            pickup_delivery=order.pickup_delivery,
            expected_ready_at=order.expected_ready_at,
            actual_ready_at=order.actual_ready_at,
            delivered_at=order.delivered_at,
            notes=order.notes,
            created_at=order.created_at,
            updated_at=order.updated_at,
        ))

    return OrderListResponse(
        data=order_responses,
        pagination=PaginationMeta(
            page=page,
            limit=limit,
            total=total,
            pages=(total + limit - 1) // limit,
        ),
        summary=OrderSummary(
            total_orders=total,
            total_amount=summary_row.total_amount or Decimal(0),
            pending_amount=summary_row.pending_amount or Decimal(0),
        ),
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    request: OrderCreate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Create a new order."""
    # Find or create customer
    result = await db.execute(
        select(Customer).where(
            and_(
                Customer.tenant_id == tenant.id,
                Customer.phone == request.customer_phone,
            )
        )
    )
    customer = result.scalar_one_or_none()

    if not customer:
        customer = Customer(
            tenant_id=tenant.id,
            phone=request.customer_phone,
            name=request.customer_name,
            first_order_at=datetime.utcnow(),
        )
        db.add(customer)
        await db.flush()
    elif request.customer_name and not customer.name:
        customer.name = request.customer_name

    # Calculate totals
    items_data = []
    subtotal = Decimal(0)
    for item in request.items:
        total = item.price * item.qty
        items_data.append({
            "name": item.name,
            "qty": item.qty,
            "price": float(item.price),
            "total": float(total),
        })
        subtotal += total

    # Get next order number
    max_order_result = await db.execute(
        select(func.max(Order.order_number)).where(Order.tenant_id == tenant.id)
    )
    max_order = max_order_result.scalar() or 0
    order_number = max_order + 1

    # Set expected ready date
    expected_ready_at = request.expected_ready_at
    if not expected_ready_at:
        default_hours = tenant.settings.get("default_ready_hours", 24)
        expected_ready_at = datetime.utcnow() + timedelta(hours=default_hours)

    # Create order
    order = Order(
        tenant_id=tenant.id,
        customer_id=customer.id,
        order_number=order_number,
        items=items_data,
        subtotal=subtotal,
        discount=Decimal(0),
        total_amount=subtotal,
        service_type=request.service_type,
        pickup_delivery=request.pickup_delivery,
        expected_ready_at=expected_ready_at,
        notes=request.notes,
        created_by=user.id,
    )
    db.add(order)

    # Create initial status log
    status_log = OrderStatusLog(
        order_id=order.id,
        new_status=OrderStatus.RECEIVED,
        changed_by=user.id,
    )
    db.add(status_log)

    # Update customer stats
    customer.total_orders += 1
    customer.outstanding += subtotal
    customer.last_order_at = datetime.utcnow()

    await db.commit()
    await db.refresh(order)
    await db.refresh(customer)

    # TODO: Send WhatsApp confirmation if request.send_whatsapp

    return OrderResponse(
        id=order.id,
        order_number=order.order_number,
        display_id=f"#{order.order_number:04d}",
        customer=CustomerBrief(
            id=customer.id,
            name=customer.name,
            phone=customer.phone,
            total_orders=customer.total_orders,
        ),
        items=[OrderItem(**item) for item in order.items],
        subtotal=order.subtotal,
        discount=order.discount,
        total_amount=order.total_amount,
        status=order.status,
        payment_status=order.payment_status,
        service_type=order.service_type,
        pickup_delivery=order.pickup_delivery,
        expected_ready_at=order.expected_ready_at,
        actual_ready_at=order.actual_ready_at,
        delivered_at=order.delivered_at,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Get order details."""
    result = await db.execute(
        select(Order).where(
            and_(
                Order.id == order_id,
                Order.tenant_id == tenant.id,
            )
        )
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    # Get customer
    customer_result = await db.execute(
        select(Customer).where(Customer.id == order.customer_id)
    )
    customer = customer_result.scalar_one()

    return OrderResponse(
        id=order.id,
        order_number=order.order_number,
        display_id=f"#{order.order_number:04d}",
        customer=CustomerBrief(
            id=customer.id,
            name=customer.name,
            phone=customer.phone,
            total_orders=customer.total_orders,
        ),
        items=[OrderItem(**item) for item in order.items],
        subtotal=order.subtotal,
        discount=order.discount,
        total_amount=order.total_amount,
        status=order.status,
        payment_status=order.payment_status,
        service_type=order.service_type,
        pickup_delivery=order.pickup_delivery,
        expected_ready_at=order.expected_ready_at,
        actual_ready_at=order.actual_ready_at,
        delivered_at=order.delivered_at,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


@router.patch("/{order_id}/status")
async def update_order_status(
    order_id: UUID,
    request: OrderStatusUpdate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Update order status."""
    result = await db.execute(
        select(Order).where(
            and_(
                Order.id == order_id,
                Order.tenant_id == tenant.id,
            )
        )
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    old_status = order.status
    order.status = request.status

    # Update timestamps based on status
    if request.status == OrderStatus.READY:
        order.actual_ready_at = datetime.utcnow()
    elif request.status == OrderStatus.DELIVERED:
        order.delivered_at = datetime.utcnow()

    # Create status log
    status_log = OrderStatusLog(
        order_id=order.id,
        old_status=old_status,
        new_status=request.status,
        changed_by=user.id,
        notes=request.notes,
    )
    db.add(status_log)

    await db.commit()

    # TODO: Send WhatsApp notification if request.send_whatsapp

    return {
        "id": order.id,
        "status": order.status.value,
        "previous_status": old_status.value,
        "whatsapp_sent": request.send_whatsapp,  # TODO: actual status
        "updated_at": order.updated_at,
    }


@router.post("/bulk/status", response_model=BulkStatusResponse)
async def bulk_update_status(
    request: BulkStatusUpdate,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Update status for multiple orders."""
    results = []
    updated = 0
    failed = 0

    for order_id in request.order_ids:
        result = await db.execute(
            select(Order).where(
                and_(
                    Order.id == order_id,
                    Order.tenant_id == tenant.id,
                )
            )
        )
        order = result.scalar_one_or_none()

        if not order:
            results.append(BulkUpdateResult(
                id=order_id,
                success=False,
                error="Order not found",
            ))
            failed += 1
            continue

        old_status = order.status
        order.status = request.status

        if request.status == OrderStatus.READY:
            order.actual_ready_at = datetime.utcnow()
        elif request.status == OrderStatus.DELIVERED:
            order.delivered_at = datetime.utcnow()

        status_log = OrderStatusLog(
            order_id=order.id,
            old_status=old_status,
            new_status=request.status,
            changed_by=user.id,
        )
        db.add(status_log)

        results.append(BulkUpdateResult(
            id=order_id,
            success=True,
            whatsapp_sent=request.send_whatsapp,  # TODO: actual status
        ))
        updated += 1

    await db.commit()

    return BulkStatusResponse(
        updated=updated,
        failed=failed,
        results=results,
    )
