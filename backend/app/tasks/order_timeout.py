"""
Background task for owner responsiveness safeguards.

Checks for pending orders where owner hasn't responded within the deadline.
- Sends "checking availability" message to customer
- Escalates owner notification (WhatsApp -> SMS if configured)
"""
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_maker
from app.models.order import Order, OrderStatus
from app.models.tenant import Tenant
from app.models.customer import Customer
from app.services.whatsapp import WhatsAppService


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

        for order in overdue_orders:
            await handle_overdue_order(db, order)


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

    # Check if we've already sent the "checking availability" message
    # by checking if deadline was extended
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

        # Send another notification to owner
        await whatsapp.notify_owner_new_order(tenant, customer, order)
        order.owner_notified_at = datetime.utcnow()

        print(f"[Timeout] Order #{order.order_number}: Sent 'checking availability' to customer")

    else:
        # Second timeout: escalate (SMS if configured)
        if tenant.settings.get("escalation_enabled", True):
            # TODO: Implement SMS escalation via provider
            # For now, just log
            print(
                f"[Timeout] Order #{order.order_number}: "
                f"ESCALATION - Owner {tenant.phone} not responding. "
                f"Would send SMS."
            )

        # Could auto-reject after further delay, but safer to just keep notifying
        order.owner_response_deadline = datetime.utcnow() + timedelta(minutes=15)

    await db.commit()


def run_check_unresponded_orders():
    """Synchronous wrapper for the async function (for Celery)."""
    asyncio.run(check_unresponded_orders())


# Celery task definition (if using Celery)
try:
    from celery import shared_task

    @shared_task(name="check_unresponded_orders")
    def celery_check_unresponded_orders():
        """Celery task to check unresponded orders."""
        run_check_unresponded_orders()
except ImportError:
    # Celery not installed, skip task registration
    pass
