"""Dashboard and analytics routes."""
from datetime import datetime, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, case
from pydantic import BaseModel

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_tenant
from app.models.user import User
from app.models.tenant import Tenant
from app.models.order import Order, OrderStatus, PaymentStatus
from app.models.customer import Customer
from app.models.whatsapp import WhatsAppMessage, MessageStatus


router = APIRouter()


class OrderStats(BaseModel):
    total: int
    received: int
    in_progress: int
    ready: int
    delivered: int


class RevenueStats(BaseModel):
    total: float
    collected: float
    pending: float


class CustomerStats(BaseModel):
    new: int
    returning: int


class WhatsAppStats(BaseModel):
    sent: int
    delivered: int
    failed: int


class DashboardSummary(BaseModel):
    period: str
    orders: OrderStats
    revenue: RevenueStats
    customers: CustomerStats
    whatsapp: WhatsAppStats


def get_period_range(period: str):
    """Get date range for period filter."""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    if period == "today":
        return today, today + timedelta(days=1)
    elif period == "yesterday":
        return today - timedelta(days=1), today
    elif period == "this_week":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=7)
    elif period == "this_month":
        start = today.replace(day=1)
        next_month = (start + timedelta(days=32)).replace(day=1)
        return start, next_month
    else:
        return today, today + timedelta(days=1)


@router.get("/summary", response_model=DashboardSummary)
async def get_dashboard_summary(
    period: str = Query("today", description="today, yesterday, this_week, this_month"),
    user: User = Depends(get_current_user),
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    """Get dashboard summary statistics."""
    start_date, end_date = get_period_range(period)

    # Order statistics
    order_stats_query = select(
        func.count().label("total"),
        func.sum(case((Order.status == OrderStatus.RECEIVED, 1), else_=0)).label("received"),
        func.sum(case((Order.status.in_([OrderStatus.WASHING, OrderStatus.IRONING]), 1), else_=0)).label("in_progress"),
        func.sum(case((Order.status == OrderStatus.READY, 1), else_=0)).label("ready"),
        func.sum(case((Order.status == OrderStatus.DELIVERED, 1), else_=0)).label("delivered"),
    ).where(
        and_(
            Order.tenant_id == tenant.id,
            Order.created_at >= start_date,
            Order.created_at < end_date,
            Order.status != OrderStatus.CANCELLED,
        )
    )
    order_result = await db.execute(order_stats_query)
    order_row = order_result.one()

    # Revenue statistics
    revenue_query = select(
        func.coalesce(func.sum(Order.total_amount), 0).label("total"),
        func.coalesce(func.sum(case(
            (Order.payment_status.in_([PaymentStatus.PAID_UPI, PaymentStatus.PAID_CASH]), Order.total_amount),
            else_=0
        )), 0).label("collected"),
        func.coalesce(func.sum(case(
            (Order.payment_status == PaymentStatus.PENDING, Order.total_amount),
            else_=0
        )), 0).label("pending"),
    ).where(
        and_(
            Order.tenant_id == tenant.id,
            Order.created_at >= start_date,
            Order.created_at < end_date,
            Order.status != OrderStatus.CANCELLED,
        )
    )
    revenue_result = await db.execute(revenue_query)
    revenue_row = revenue_result.one()

    # Customer statistics
    new_customers_query = select(func.count()).where(
        and_(
            Customer.tenant_id == tenant.id,
            Customer.first_order_at >= start_date,
            Customer.first_order_at < end_date,
        )
    )
    new_result = await db.execute(new_customers_query)
    new_customers = new_result.scalar()

    returning_query = select(func.count(func.distinct(Order.customer_id))).where(
        and_(
            Order.tenant_id == tenant.id,
            Order.created_at >= start_date,
            Order.created_at < end_date,
        )
    )
    total_customers_result = await db.execute(returning_query)
    total_customers = total_customers_result.scalar() or 0
    returning_customers = max(0, total_customers - (new_customers or 0))

    # WhatsApp statistics
    wa_query = select(
        func.count().label("sent"),
        func.sum(case((WhatsAppMessage.status == MessageStatus.DELIVERED, 1), else_=0)).label("delivered"),
        func.sum(case((WhatsAppMessage.status == MessageStatus.FAILED, 1), else_=0)).label("failed"),
    ).where(
        and_(
            WhatsAppMessage.tenant_id == tenant.id,
            WhatsAppMessage.created_at >= start_date,
            WhatsAppMessage.created_at < end_date,
        )
    )
    wa_result = await db.execute(wa_query)
    wa_row = wa_result.one()

    return DashboardSummary(
        period=period,
        orders=OrderStats(
            total=order_row.total or 0,
            received=order_row.received or 0,
            in_progress=order_row.in_progress or 0,
            ready=order_row.ready or 0,
            delivered=order_row.delivered or 0,
        ),
        revenue=RevenueStats(
            total=float(revenue_row.total or 0),
            collected=float(revenue_row.collected or 0),
            pending=float(revenue_row.pending or 0),
        ),
        customers=CustomerStats(
            new=new_customers or 0,
            returning=returning_customers,
        ),
        whatsapp=WhatsAppStats(
            sent=wa_row.sent or 0,
            delivered=wa_row.delivered or 0,
            failed=wa_row.failed or 0,
        ),
    )
