"""Payment management routes."""
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_tenant, require_payment_access
from app.models.user import User
from app.models.tenant import Tenant
from app.models.order import Order, PaymentStatus
from app.models.payment import Payment, PaymentMethod, PaymentRecordStatus
from app.models.customer import Customer
from app.schemas.payment import (
    MarkPaidRequest,
    UPILinkRequest,
    UPILinkResponse,
    PendingPaymentsResponse,
    PendingPaymentItem,
)


router = APIRouter()


@router.post("/upi-link", response_model=UPILinkResponse)
async def generate_upi_link(
    request: UPILinkRequest,
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Generate UPI payment link for an order."""
    # Get order
    result = await db.execute(
        select(Order).where(
            and_(
                Order.id == request.order_id,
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

    if not tenant.upi_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="UPI ID not configured. Please update in settings.",
        )

    amount = request.amount or order.total_amount
    display_id = f"#{order.order_number:04d}"

    # Generate UPI link
    # Format: upi://pay?pa={upi_id}&pn={name}&am={amount}&tn={note}
    upi_link = (
        f"upi://pay?"
        f"pa={quote(tenant.upi_id)}&"
        f"pn={quote(tenant.name)}&"
        f"am={amount}&"
        f"tn={quote(f'Order {display_id}')}"
    )

    return UPILinkResponse(
        upi_link=upi_link,
        amount=amount,
        order_display_id=display_id,
    )


@router.post("/{order_id}/mark-paid")
async def mark_order_paid(
    order_id: UUID,
    request: MarkPaidRequest,
    user: User = Depends(require_payment_access),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Mark an order as paid (cash or manual entry)."""
    # Get order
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

    if order.payment_status in (PaymentStatus.PAID_UPI, PaymentStatus.PAID_CASH):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order is already paid",
        )

    amount = request.amount or order.total_amount

    # Create payment record
    payment = Payment(
        tenant_id=tenant.id,
        order_id=order.id,
        amount=amount,
        method=request.method,
        status=PaymentRecordStatus.COMPLETED,
        notes=request.notes,
        recorded_by=user.id,
        paid_at=datetime.utcnow(),
    )
    db.add(payment)

    # Update order payment status
    if request.method == PaymentMethod.CASH:
        order.payment_status = PaymentStatus.PAID_CASH
    else:
        order.payment_status = PaymentStatus.PAID_UPI

    # Update customer outstanding
    customer_result = await db.execute(
        select(Customer).where(Customer.id == order.customer_id)
    )
    customer = customer_result.scalar_one()
    customer.outstanding -= order.total_amount
    customer.total_spent += order.total_amount

    await db.commit()

    return {
        "success": True,
        "message": "Payment recorded",
        "order_id": str(order.id),
        "amount": float(amount),
        "method": request.method.value,
    }


@router.get("/pending", response_model=PendingPaymentsResponse)
async def list_pending_payments(
    user: User = Depends(require_payment_access),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """List all orders with pending payments."""
    result = await db.execute(
        select(Order).where(
            and_(
                Order.tenant_id == tenant.id,
                Order.payment_status == PaymentStatus.PENDING,
                Order.status != "cancelled",
            )
        ).order_by(Order.created_at.desc())
    )
    orders = result.scalars().all()

    pending_items = []
    total_pending = Decimal(0)

    for order in orders:
        # Get customer
        customer_result = await db.execute(
            select(Customer).where(Customer.id == order.customer_id)
        )
        customer = customer_result.scalar_one()

        days_pending = (datetime.utcnow() - order.created_at.replace(tzinfo=None)).days

        pending_items.append(PendingPaymentItem(
            order_id=order.id,
            display_id=f"#{order.order_number:04d}",
            customer_name=customer.name,
            customer_phone=customer.phone,
            amount=order.total_amount,
            order_status=order.status.value,
            days_pending=days_pending,
            created_at=order.created_at,
        ))

        total_pending += order.total_amount

    return PendingPaymentsResponse(
        data=pending_items,
        total_pending=total_pending,
        count=len(pending_items),
    )
