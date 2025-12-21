"""
Background tasks for analytics aggregation.

- Daily order statistics
- Revenue trends
- Customer insights
"""
import asyncio
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import select, func, and_, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.models.order import Order, OrderStatus, PaymentStatus
from app.models.tenant import Tenant
from app.models.customer import Customer

logger = logging.getLogger(__name__)


async def aggregate_daily_stats():
    """Aggregate daily statistics for all tenants."""
    async with async_session_maker() as db:
        # Get all active tenants
        result = await db.execute(
            select(Tenant).where(Tenant.is_active == True)
        )
        tenants = result.scalars().all()

        logger.info(f"Aggregating daily stats for {len(tenants)} tenants")

        for tenant in tenants:
            try:
                await aggregate_tenant_stats(db, tenant)
            except Exception as e:
                logger.error(f"Stats aggregation failed for tenant {tenant.id}: {e}")


async def aggregate_tenant_stats(db: AsyncSession, tenant: Tenant):
    """Aggregate statistics for a single tenant."""
    today = datetime.utcnow().date()
    yesterday = today - timedelta(days=1)
    start_of_yesterday = datetime.combine(yesterday, datetime.min.time())
    end_of_yesterday = datetime.combine(today, datetime.min.time())

    # Get order statistics for yesterday
    order_stats = await db.execute(
        select(
            func.count(Order.id).label("total_orders"),
            func.sum(Order.total_amount).label("total_revenue"),
            func.avg(Order.total_amount).label("avg_order_value"),
            func.count(case((Order.status == OrderStatus.DELIVERED, 1))).label("delivered"),
            func.count(case((Order.status == OrderStatus.CANCELLED, 1))).label("cancelled"),
            func.count(case((Order.status == OrderStatus.REJECTED, 1))).label("rejected"),
            func.count(case((Order.payment_status == PaymentStatus.PAID, 1))).label("paid_orders"),
        ).where(
            and_(
                Order.tenant_id == tenant.id,
                Order.created_at >= start_of_yesterday,
                Order.created_at < end_of_yesterday,
            )
        )
    )
    stats = order_stats.first()

    # Get new customer count
    new_customers = await db.execute(
        select(func.count(Customer.id)).where(
            and_(
                Customer.tenant_id == tenant.id,
                Customer.created_at >= start_of_yesterday,
                Customer.created_at < end_of_yesterday,
            )
        )
    )
    new_customer_count = new_customers.scalar() or 0

    # Get repeat customer orders
    repeat_orders = await db.execute(
        select(func.count(Order.id)).where(
            and_(
                Order.tenant_id == tenant.id,
                Order.created_at >= start_of_yesterday,
                Order.created_at < end_of_yesterday,
                Order.customer_id.in_(
                    select(Customer.id).where(Customer.total_orders > 1)
                ),
            )
        )
    )
    repeat_order_count = repeat_orders.scalar() or 0

    # Store in tenant settings or a dedicated analytics table
    daily_stats = {
        "date": yesterday.isoformat(),
        "orders": {
            "total": stats.total_orders or 0,
            "delivered": stats.delivered or 0,
            "cancelled": stats.cancelled or 0,
            "rejected": stats.rejected or 0,
        },
        "revenue": {
            "total": float(stats.total_revenue or 0),
            "average_order": float(stats.avg_order_value or 0),
        },
        "payments": {
            "paid_orders": stats.paid_orders or 0,
            "collection_rate": (
                (stats.paid_orders / stats.total_orders * 100)
                if stats.total_orders
                else 0
            ),
        },
        "customers": {
            "new": new_customer_count,
            "repeat_orders": repeat_order_count,
        },
    }

    # Update tenant analytics (stored in settings for now)
    if not tenant.settings:
        tenant.settings = {}

    if "analytics" not in tenant.settings:
        tenant.settings["analytics"] = {"daily": []}

    # Keep last 30 days
    tenant.settings["analytics"]["daily"] = (
        tenant.settings["analytics"].get("daily", [])[-29:] + [daily_stats]
    )

    await db.commit()

    logger.info(
        f"Tenant {tenant.id} stats: {stats.total_orders} orders, "
        f"₹{stats.total_revenue or 0} revenue"
    )


async def get_analytics_summary(db: AsyncSession, tenant_id: str, days: int = 7):
    """Get analytics summary for a tenant."""
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    # Order trends
    daily_orders = await db.execute(
        select(
            func.date(Order.created_at).label("date"),
            func.count(Order.id).label("orders"),
            func.sum(Order.total_amount).label("revenue"),
        ).where(
            and_(
                Order.tenant_id == tenant_id,
                Order.created_at >= start_date,
                Order.created_at <= end_date,
            )
        ).group_by(func.date(Order.created_at)).order_by(func.date(Order.created_at))
    )
    trends = [
        {
            "date": row.date.isoformat(),
            "orders": row.orders,
            "revenue": float(row.revenue or 0),
        }
        for row in daily_orders.fetchall()
    ]

    # Top items
    # Note: This would need items to be a proper table relationship
    # For now, return empty list
    top_items = []

    # Customer stats
    total_customers = await db.execute(
        select(func.count(Customer.id)).where(
            Customer.tenant_id == tenant_id
        )
    )

    repeat_customers = await db.execute(
        select(func.count(Customer.id)).where(
            and_(
                Customer.tenant_id == tenant_id,
                Customer.total_orders > 1,
            )
        )
    )

    return {
        "trends": trends,
        "top_items": top_items,
        "customers": {
            "total": total_customers.scalar() or 0,
            "repeat": repeat_customers.scalar() or 0,
        },
    }


def run_daily_stats():
    """Sync wrapper for daily stats aggregation."""
    asyncio.run(aggregate_daily_stats())


# Celery tasks
try:
    from app.core.celery_app import celery_app

    @celery_app.task(name="app.tasks.analytics.aggregate_daily_stats_task")
    def aggregate_daily_stats_task():
        """Celery task for daily stats aggregation."""
        run_daily_stats()

except ImportError:
    pass
