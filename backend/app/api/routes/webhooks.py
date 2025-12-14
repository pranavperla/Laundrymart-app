"""Webhook routes for external integrations."""
from fastapi import APIRouter, Request, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import async_session_maker
from app.models.customer import Customer
from app.models.order import Order
from app.models.whatsapp import WhatsAppMessage, MessageDirection, MessageStatus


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
    """Handle incoming WhatsApp message from customer."""
    try:
        message_payload = payload.get("payload", {})
        sender = message_payload.get("source")  # Customer phone number
        text = message_payload.get("payload", {}).get("text", "")

        if not sender:
            return

        # Find customer by phone
        # Normalize phone number (add +91 if missing)
        if not sender.startswith("+"):
            sender = f"+{sender}"
        if not sender.startswith("+91"):
            sender = f"+91{sender[-10:]}"

        # Check for auto-reply keywords
        text_lower = text.strip().lower()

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

    # TODO: Send status message via WhatsApp service
    status_text = {
        "received": "received and will be processed soon",
        "washing": "currently being washed",
        "ironing": "being ironed",
        "ready": "ready for pickup",
        "delivered": "already delivered",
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
