"""
Background task for owner responsiveness safeguards.

Checks for pending orders where owner hasn't responded within the deadline.
- Sends "checking availability" message to customer
- Escalates owner notification (WhatsApp -> SMS if configured)
"""
import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.models.order import Order, OrderStatus
from app.models.tenant import Tenant
from app.models.customer import Customer
from app.services.whatsapp import WhatsAppService
from app.services.sms import get_sms_service

logger = logging.getLogger(__name__)


async def check_unresponded_orders():
    """
    Check for orders pending confirmation past their deadline.
    Called periodically by Celery beat or cron.
    """
    async with async_session_maker() as db:
        now = datetime.utcnow()

        # Find orders past their response deadline
        result = await db.execute(
            select(Order).where(
                and_(
                    Order.status == OrderStatus.PENDING_CONFIRMATION,
                    Order.owner_response_deadline < now,
                    Order.owner_response_deadline.isnot(None),
                )
            )
        )
        overdue_orders = result.scalars().all()

        logger.info(f"Found {len(overdue_orders)} overdue orders")

        for order in overdue_orders:
            try:
                await handle_overdue_order(db, order)
            except Exception as e:
                logger.error(f"Error handling order #{order.order_number}: {e}")


async def handle_overdue_order(db: AsyncSession, order: Order):
    """Handle a single overdue order."""
    # Get tenant and customer
    tenant_result = await db.execute(
        select(Tenant).where(Tenant.id == order.tenant_id)
    )
    tenant = tenant_result.scalar_one()

    customer_result = await db.execute(
        select(Customer).where(Customer.id == order.customer_id)
    )
    customer = customer_result.scalar_one()

    # Check timing thresholds
    original_timeout = tenant.settings.get("owner_response_timeout_minutes", 15)
    escalation_timeout = tenant.settings.get("escalation_sms_after_minutes", 30)

    time_since_created = (datetime.utcnow() - order.created_at).total_seconds() / 60

    whatsapp = WhatsAppService(db)

    if time_since_created < escalation_timeout:
        # First timeout: send "checking availability" to customer
        await whatsapp.send_checking_availability(tenant, customer, order)

        # Extend deadline for escalation
        order.owner_response_deadline = datetime.utcnow() + timedelta(
            minutes=(escalation_timeout - original_timeout)
        )

        # Send another WhatsApp notification to owner
        await whatsapp.notify_owner_new_order(tenant, customer, order)
        order.owner_notified_at = datetime.utcnow()

        logger.info(
            f"Order #{order.order_number}: Sent 'checking availability' to customer, "
            f"re-notified owner via WhatsApp"
        )

    else:
        # Second timeout: escalate via SMS
        if tenant.settings.get("escalation_enabled", True):
            sms_service = get_sms_service()

            success, result = await sms_service.send_escalation_alert(
                owner_phone=tenant.phone,
                order_number=order.order_number,
                customer_name=customer.name or "Customer",
                amount=float(order.total_amount),
            )

            if success:
                logger.info(
                    f"Order #{order.order_number}: SMS escalation sent to {tenant.phone}"
                )
            else:
                logger.error(
                    f"Order #{order.order_number}: SMS escalation failed: {result}"
                )

        # Extend deadline again (keep trying)
        order.owner_response_deadline = datetime.utcnow() + timedelta(minutes=15)

    await db.commit()


def run_check_unresponded_orders():
    """Synchronous wrapper for the async function (for Celery)."""
    asyncio.run(check_unresponded_orders())


# Celery task definition
try:
    from app.core.celery_app import celery_app

    @celery_app.task(name="app.tasks.order_timeout.check_unresponded_orders_task")
    def check_unresponded_orders_task():
        """Celery task to check unresponded orders."""
        run_check_unresponded_orders()
except ImportError:
    # Celery not available
    pass
