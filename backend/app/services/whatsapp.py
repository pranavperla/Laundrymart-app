"""WhatsApp messaging service."""
import httpx
from typing import Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.tenant import Tenant
from app.models.customer import Customer
from app.models.order import Order
from app.models.whatsapp import WhatsAppMessage, MessageDirection, MessageStatus


# Default message templates
DEFAULT_TEMPLATES = {
    "order_confirmation": """🧺 Order Received - #{order_id}

Items: {item_list}
Amount: ₹{amount}
Ready by: {ready_date}

Track status anytime - reply STATUS

- {laundry_name}""",

    "status_update": """📦 Order #{order_id} Update

Status: {status} ✓

{status_message}

- {laundry_name}""",

    "ready_notification": """✅ Your clothes are ready!

Order: #{order_id}
Amount: ₹{amount}

📍 Pickup from: {address}

💳 Pay now: {payment_link}

- {laundry_name}""",

    "payment_reminder": """🔔 Gentle reminder

Order #{order_id} - ₹{amount} pending

💳 Pay: {payment_link}

- {laundry_name}""",

    "pickup_reminder": """⚠️ Your order is waiting

#{order_id} ready since {ready_date}

Please collect soon.

📍 {address}
📞 {phone}

- {laundry_name}""",
}

STATUS_MESSAGES = {
    "received": "We've received your clothes and will start processing soon.",
    "washing": "Your clothes are currently being washed.",
    "ironing": "Your clothes are being ironed to perfection.",
    "ready": "Your order is ready for pickup!",
    "delivered": "Your order has been delivered. Thank you!",
}


class WhatsAppService:
    """Service for sending WhatsApp messages."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.provider = settings.WHATSAPP_PROVIDER

    async def send_message(
        self,
        tenant: Tenant,
        customer: Customer,
        order: Optional[Order],
        template_name: str,
        custom_params: Optional[dict] = None,
    ) -> WhatsAppMessage:
        """Send a WhatsApp message to a customer."""
        # Get template
        templates = {**DEFAULT_TEMPLATES, **tenant.message_templates}
        template = templates.get(template_name, "")

        if not template:
            raise ValueError(f"Template not found: {template_name}")

        # Build params
        params = {
            "laundry_name": tenant.name,
            "address": tenant.address or "",
            "phone": tenant.phone,
            **(custom_params or {}),
        }

        if order:
            params.update({
                "order_id": f"{order.order_number:04d}",
                "amount": f"{order.total_amount:.0f}",
                "item_list": self._format_items(order.items),
                "ready_date": self._format_date(order.expected_ready_at),
                "status": order.status.value.replace("_", " ").title(),
                "status_message": STATUS_MESSAGES.get(order.status.value, ""),
                "payment_link": self._generate_upi_link(tenant, order),
            })

        # Format message
        content = template.format(**params)

        # Create message record
        message = WhatsAppMessage(
            tenant_id=tenant.id,
            customer_id=customer.id,
            order_id=order.id if order else None,
            direction=MessageDirection.OUTBOUND,
            template_name=template_name,
            template_params=params,
            content=content,
            from_phone=tenant.whatsapp_phone or tenant.phone,
            to_phone=customer.phone,
            status=MessageStatus.PENDING,
        )
        self.db.add(message)
        await self.db.flush()

        # Send via provider
        try:
            provider_id = await self._send_via_provider(
                to_phone=customer.phone,
                message=content,
                tenant=tenant,
            )
            message.provider_message_id = provider_id
            message.status = MessageStatus.SENT
            message.sent_at = datetime.utcnow()
        except Exception as e:
            message.status = MessageStatus.FAILED
            message.error_message = str(e)

        await self.db.commit()
        return message

    async def send_order_confirmation(
        self,
        tenant: Tenant,
        customer: Customer,
        order: Order,
    ) -> WhatsAppMessage:
        """Send order confirmation message."""
        return await self.send_message(
            tenant=tenant,
            customer=customer,
            order=order,
            template_name="order_confirmation",
        )

    async def send_status_update(
        self,
        tenant: Tenant,
        customer: Customer,
        order: Order,
    ) -> WhatsAppMessage:
        """Send order status update message."""
        template = "ready_notification" if order.status.value == "ready" else "status_update"
        return await self.send_message(
            tenant=tenant,
            customer=customer,
            order=order,
            template_name=template,
        )

    async def send_payment_reminder(
        self,
        tenant: Tenant,
        customer: Customer,
        order: Order,
    ) -> WhatsAppMessage:
        """Send payment reminder message."""
        return await self.send_message(
            tenant=tenant,
            customer=customer,
            order=order,
            template_name="payment_reminder",
        )

    async def _send_via_provider(
        self,
        to_phone: str,
        message: str,
        tenant: Tenant,
    ) -> str:
        """Send message via WhatsApp provider."""
        if self.provider == "gupshup":
            return await self._send_via_gupshup(to_phone, message)
        elif self.provider == "twilio":
            return await self._send_via_twilio(to_phone, message)
        else:
            # Development mode - just log
            print(f"[WhatsApp DEV] To: {to_phone}")
            print(f"[WhatsApp DEV] Message: {message}")
            return f"dev_{datetime.utcnow().timestamp()}"

    async def _send_via_gupshup(self, to_phone: str, message: str) -> str:
        """Send message via Gupshup."""
        if not settings.GUPSHUP_API_KEY:
            raise ValueError("Gupshup API key not configured")

        url = "https://api.gupshup.io/sm/api/v1/msg"
        headers = {
            "apikey": settings.GUPSHUP_API_KEY,
            "Content-Type": "application/x-www-form-urlencoded",
        }
        data = {
            "channel": "whatsapp",
            "source": settings.GUPSHUP_SOURCE_NUMBER,
            "destination": to_phone.replace("+", ""),
            "message": message,
            "src.name": settings.GUPSHUP_APP_NAME,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, data=data)
            response.raise_for_status()
            result = response.json()
            return result.get("messageId", "")

    async def _send_via_twilio(self, to_phone: str, message: str) -> str:
        """Send message via Twilio."""
        if not settings.TWILIO_ACCOUNT_SID:
            raise ValueError("Twilio credentials not configured")

        url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
        auth = (settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        data = {
            "From": f"whatsapp:{settings.TWILIO_WHATSAPP_NUMBER}",
            "To": f"whatsapp:{to_phone}",
            "Body": message,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, auth=auth, data=data)
            response.raise_for_status()
            result = response.json()
            return result.get("sid", "")

    def _format_items(self, items: list) -> str:
        """Format order items for message."""
        return ", ".join(
            f"{item['qty']}x {item['name']}"
            for item in items
        )

    def _format_date(self, dt: Optional[datetime]) -> str:
        """Format datetime for message."""
        if not dt:
            return "Soon"
        return dt.strftime("%b %d, %I:%M %p")

    def _generate_upi_link(self, tenant: Tenant, order: Order) -> str:
        """Generate UPI payment link."""
        if not tenant.upi_id:
            return ""
        from urllib.parse import quote
        return (
            f"upi://pay?"
            f"pa={quote(tenant.upi_id)}&"
            f"pn={quote(tenant.name)}&"
            f"am={order.total_amount}&"
            f"tn={quote(f'Order #{order.order_number:04d}')}"
        )
