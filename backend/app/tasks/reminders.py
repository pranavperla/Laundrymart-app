"""
Background tasks for sending reminders.

- Payment reminders for unpaid orders
- Pickup reminders for ready orders
"""
import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.models.order import Order, OrderStatus, PaymentStatus
from app.models.tenant import Tenant
from app.models.customer import Customer
from app.services.whatsapp import WhatsAppService

logger = logging.getLogger(__name__)


async def send_payment_reminders():
    """Send payment reminders for ready orders with pending payment."""
    async with async_session_maker() as db:
        now = datetime.utcnow()
        reminder_threshold = now - timedelta(hours=24)

        # Find ready orders with pending payment, older than 24 hours
        result = await db.execute(
            select(Order).where(
                and_(
                    Order.status == OrderStatus.READY,
                    Order.payment_status == PaymentStatus.PENDING,
                    Order.actual_ready_at < reminder_threshold,
                )
            )
        )
        orders = result.scalars().all()

        logger.info(f"Found {len(orders)} orders for payment reminder")

        for order in orders:
            try:
                await send_single_payment_reminder(db, order)
            except Exception as e:
                logger.error(f"Payment reminder failed for order #{order.order_number}: {e}")


async def send_single_payment_reminder(db: AsyncSession, order: Order):
    """Send payment reminder for a single order."""
    tenant_result = await db.execute(
        select(Tenant).where(Tenant.id == order.tenant_id)
    )
    tenant = tenant_result.scalar_one()

    customer_result = await db.execute(
        select(Customer).where(Customer.id == order.customer_id)
    )
    customer = customer_result.scalar_one()

    # Check if auto-send is enabled
    if not tenant.settings.get("auto_send_whatsapp", True):
        return

    whatsapp = WhatsAppService(db)
    await whatsapp.send_payment_reminder(tenant, customer, order)

    logger.info(f"Sent payment reminder for order #{order.order_number}")


async def send_pickup_reminders():
    """Send pickup reminders for orders ready for more than 48 hours."""
    async with async_session_maker() as db:
        now = datetime.utcnow()
        reminder_threshold = now - timedelta(hours=48)

        # Find ready orders older than 48 hours
        result = await db.execute(
            select(Order).where(
                and_(
                    Order.status == OrderStatus.READY,
                    Order.actual_ready_at < reminder_threshold,
                )
            )
        )
        orders = result.scalars().all()

        logger.info(f"Found {len(orders)} orders for pickup reminder")

        for order in orders:
            try:
                await send_single_pickup_reminder(db, order)
            except Exception as e:
                logger.error(f"Pickup reminder failed for order #{order.order_number}: {e}")


async def send_single_pickup_reminder(db: AsyncSession, order: Order):
    """Send pickup reminder for a single order."""
    tenant_result = await db.execute(
        select(Tenant).where(Tenant.id == order.tenant_id)
    )
    tenant = tenant_result.scalar_one()

    customer_result = await db.execute(
        select(Customer).where(Customer.id == order.customer_id)
    )
    customer = customer_result.scalar_one()

    if not tenant.settings.get("auto_send_whatsapp", True):
        return

    whatsapp = WhatsAppService(db)
    await whatsapp.send_message(
        tenant=tenant,
        customer=customer,
        order=order,
        template_name="pickup_reminder",
    )

    logger.info(f"Sent pickup reminder for order #{order.order_number}")


def run_payment_reminders():
    """Sync wrapper for payment reminders."""
    asyncio.run(send_payment_reminders())


def run_pickup_reminders():
    """Sync wrapper for pickup reminders."""
    asyncio.run(send_pickup_reminders())


# Celery tasks
try:
    from app.core.celery_app import celery_app

    @celery_app.task(name="app.tasks.reminders.send_payment_reminders_task")
    def send_payment_reminders_task():
        """Celery task for payment reminders."""
        run_payment_reminders()

    @celery_app.task(name="app.tasks.reminders.send_pickup_reminders_task")
    def send_pickup_reminders_task():
        """Celery task for pickup reminders."""
        run_pickup_reminders()
except ImportError:
    pass
