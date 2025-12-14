"""Webhook routes for external integrations."""
import re
from datetime import datetime, timedelta
from fastapi import APIRouter, Request, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.core.database import async_session_maker
from app.models.customer import Customer
from app.models.order import Order, OrderStatus, OrderStatusLog
from app.models.tenant import Tenant
from app.models.whatsapp import WhatsAppMessage, MessageDirection, MessageStatus
from app.services.whatsapp import WhatsAppService


router = APIRouter()


@router.post("/whatsapp")
async def whatsapp_webhook(request: Request):
    """
    Handle incoming WhatsApp messages and delivery receipts.

    This endpoint receives webhooks from WhatsApp Business API providers
    (Gupshup, Twilio, etc.)
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload",
        )

    # Log the webhook for debugging
    print(f"[WhatsApp Webhook] Received: {payload}")

    # Determine webhook type based on provider format
    # This handles Gupshup format - adjust for other providers

    message_type = payload.get("type")

    async with async_session_maker() as db:
        if message_type == "message":
            # Incoming message from customer
            await handle_incoming_message(db, payload)
        elif message_type == "message-event":
            # Delivery receipt / status update
            await handle_delivery_receipt(db, payload)

    return {"status": "ok"}


async def handle_incoming_message(db: AsyncSession, payload: dict):
    """Handle incoming WhatsApp message from customer or owner."""
    try:
        message_payload = payload.get("payload", {})
        sender = message_payload.get("source")  # Phone number
        text = message_payload.get("payload", {}).get("text", "")

        if not sender:
            return

        # Normalize phone number (add +91 if missing)
        if not sender.startswith("+"):
            sender = f"+{sender}"
        if not sender.startswith("+91"):
            sender = f"+91{sender[-10:]}"

        text_stripped = text.strip()
        text_lower = text_stripped.lower()

        # Check if this is from a tenant owner (for CONFIRM/REJECT commands)
        tenant_result = await db.execute(
            select(Tenant).where(Tenant.phone == sender)
        )
        tenant = tenant_result.scalar_one_or_none()

        if tenant:
            # This is from an owner - check for order commands
            await handle_owner_command(db, tenant, text_stripped)
            return

        # Otherwise, it's from a customer
        if text_lower in ("status", "order", "my order"):
            await handle_status_inquiry(db, sender)
        elif text_lower in ("hi", "hello"):
            # Could send a welcome message
            pass
        else:
            # Log unhandled message for manual review
            print(f"[WhatsApp] Unhandled message from {sender}: {text}")

    except Exception as e:
        print(f"[WhatsApp] Error handling incoming message: {e}")


async def handle_owner_command(db: AsyncSession, tenant: Tenant, text: str):
    """
    Handle owner commands via WhatsApp.
    Supports: CONFIRM 0001, REJECT 0001, etc.
    """
    text_upper = text.upper()

    # Parse command
    confirm_match = re.match(r"CONFIRM\s+#?(\d+)", text_upper)
    reject_match = re.match(r"REJECT\s+#?(\d+)", text_upper)

    if confirm_match:
        order_number = int(confirm_match.group(1))
        await process_owner_confirm(db, tenant, order_number)
    elif reject_match:
        order_number = int(reject_match.group(1))
        # Try to extract reason after order number
        reason_match = re.search(r"REJECT\s+#?\d+\s*(.*)", text, re.IGNORECASE)
        reason = reason_match.group(1).strip() if reason_match and reason_match.group(1) else "Capacity constraints"
        await process_owner_reject(db, tenant, order_number, reason)
    else:
        print(f"[WhatsApp] Unknown owner command from {tenant.phone}: {text}")


async def process_owner_confirm(db: AsyncSession, tenant: Tenant, order_number: int):
    """Process owner confirmation via WhatsApp."""
    # Find the order
    order_result = await db.execute(
        select(Order).where(
            and_(
                Order.tenant_id == tenant.id,
                Order.order_number == order_number,
            )
        )
    )
    order = order_result.scalar_one_or_none()

    if not order:
        print(f"[WhatsApp] Owner confirm: Order #{order_number} not found for tenant {tenant.name}")
        return

    if order.status != OrderStatus.PENDING_CONFIRMATION:
        print(f"[WhatsApp] Owner confirm: Order #{order_number} not pending (status: {order.status.value})")
        return

    # Confirm the order
    old_status = order.status
    order.status = OrderStatus.RECEIVED
    order.confirmed_at = datetime.utcnow()

    # Set expected ready time
    default_hours = tenant.settings.get("default_ready_hours", 24)
    order.expected_ready_at = datetime.utcnow() + timedelta(hours=default_hours)

    # Create status log
    status_log = OrderStatusLog(
        order_id=order.id,
        old_status=old_status,
        new_status=OrderStatus.RECEIVED,
        notes="Confirmed via WhatsApp",
    )
    db.add(status_log)

    await db.commit()

    # Send confirmation to customer
    customer_result = await db.execute(
        select(Customer).where(Customer.id == order.customer_id)
    )
    customer = customer_result.scalar_one()

    whatsapp = WhatsAppService(db)
    await whatsapp.send_order_confirmed(tenant, customer, order)

    print(f"[WhatsApp] Order #{order_number} confirmed by owner via WhatsApp")


async def process_owner_reject(db: AsyncSession, tenant: Tenant, order_number: int, reason: str):
    """Process owner rejection via WhatsApp."""
    # Find the order
    order_result = await db.execute(
        select(Order).where(
            and_(
                Order.tenant_id == tenant.id,
                Order.order_number == order_number,
            )
        )
    )
    order = order_result.scalar_one_or_none()

    if not order:
        print(f"[WhatsApp] Owner reject: Order #{order_number} not found for tenant {tenant.name}")
        return

    if order.status != OrderStatus.PENDING_CONFIRMATION:
        print(f"[WhatsApp] Owner reject: Order #{order_number} not pending (status: {order.status.value})")
        return

    # Reject the order
    old_status = order.status
    order.status = OrderStatus.REJECTED
    order.rejection_reason = reason

    # Create status log
    status_log = OrderStatusLog(
        order_id=order.id,
        old_status=old_status,
        new_status=OrderStatus.REJECTED,
        notes=f"Rejected via WhatsApp: {reason}",
    )
    db.add(status_log)

    # Revert customer stats
    customer_result = await db.execute(
        select(Customer).where(Customer.id == order.customer_id)
    )
    customer = customer_result.scalar_one()
    customer.total_orders -= 1
    customer.outstanding -= order.total_amount

    await db.commit()

    # Send rejection to customer
    whatsapp = WhatsAppService(db)
    await whatsapp.send_order_rejected(tenant, customer, order, reason)

    print(f"[WhatsApp] Order #{order_number} rejected by owner via WhatsApp: {reason}")


async def handle_status_inquiry(db: AsyncSession, phone: str):
    """Handle customer asking for order status."""
    # Find customer
    result = await db.execute(
        select(Customer).where(Customer.phone == phone)
    )
    customer = result.scalar_one_or_none()

    if not customer:
        # Customer not found - could send "No orders found" message
        print(f"[WhatsApp] Status inquiry from unknown number: {phone}")
        return

    # Get latest order
    order_result = await db.execute(
        select(Order).where(Order.customer_id == customer.id)
        .order_by(Order.created_at.desc())
        .limit(1)
    )
    order = order_result.scalar_one_or_none()

    if not order:
        print(f"[WhatsApp] No orders found for customer: {phone}")
        return

    # Status text with honest pending state
    status_text = {
        "pending_confirmation": "being reviewed - we'll confirm shortly",
        "received": "confirmed and being processed",
        "washing": "currently being washed",
        "ironing": "being ironed",
        "ready": "ready for pickup",
        "delivered": "already delivered",
        "rejected": "could not be accepted",
    }.get(order.status.value, order.status.value)

    message = f"Your order #{order.order_number:04d} is {status_text}. Amount: ₹{order.total_amount}"
    print(f"[WhatsApp] Would send to {phone}: {message}")


async def handle_delivery_receipt(db: AsyncSession, payload: dict):
    """Handle delivery receipt / status update."""
    try:
        event_payload = payload.get("payload", {})
        message_id = event_payload.get("gsId") or event_payload.get("id")
        status_type = event_payload.get("type")  # sent, delivered, read, failed

        if not message_id:
            return

        # Update message status in database
        result = await db.execute(
            select(WhatsAppMessage).where(
                WhatsAppMessage.provider_message_id == message_id
            )
        )
        message = result.scalar_one_or_none()

        if message:
            if status_type == "sent":
                message.status = MessageStatus.SENT
            elif status_type == "delivered":
                message.status = MessageStatus.DELIVERED
            elif status_type == "read":
                message.status = MessageStatus.READ
            elif status_type == "failed":
                message.status = MessageStatus.FAILED
                message.error_message = event_payload.get("reason", "Unknown error")

            await db.commit()

    except Exception as e:
        print(f"[WhatsApp] Error handling delivery receipt: {e}")


@router.get("/whatsapp/verify")
async def verify_whatsapp_webhook(
    hub_mode: str = None,
    hub_challenge: str = None,
    hub_verify_token: str = None,
):
    """
    Verify webhook endpoint for WhatsApp Business API.
    Required for initial webhook registration.
    """
    # Verify token should match your configured value
    expected_token = "laundryos_webhook_verify_token"

    if hub_mode == "subscribe" and hub_verify_token == expected_token:
        return int(hub_challenge) if hub_challenge else "OK"

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Verification failed",
    )
