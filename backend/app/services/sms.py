"""
SMS Service for escalation alerts.

Supports multiple providers:
- MSG91 (India-focused)
- Twilio (Global)
"""
import httpx
import logging
from typing import Optional
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)


class SMSService:
    """
    SMS service for sending escalation alerts to owners.

    Used when owner doesn't respond to WhatsApp notifications.
    """

    def __init__(self):
        self.provider = getattr(settings, 'SMS_PROVIDER', 'msg91')

    async def send_sms(
        self,
        to_phone: str,
        message: str,
    ) -> tuple[bool, Optional[str]]:
        """
        Send SMS to a phone number.

        Returns (success, message_id or error).
        """
        # Normalize phone number
        phone = self._normalize_phone(to_phone)

        try:
            if self.provider == "msg91":
                return await self._send_via_msg91(phone, message)
            elif self.provider == "twilio":
                return await self._send_via_twilio(phone, message)
            else:
                # Development mode - just log
                logger.info(f"[SMS DEV] To: {phone}, Message: {message}")
                return True, f"dev_{datetime.utcnow().timestamp()}"

        except Exception as e:
            logger.error(f"SMS send failed: {e}")
            return False, str(e)

    async def send_escalation_alert(
        self,
        owner_phone: str,
        order_number: int,
        customer_name: str,
        amount: float,
    ) -> tuple[bool, Optional[str]]:
        """
        Send escalation alert to owner about pending order.
        """
        message = (
            f"URGENT: Order #{order_number:04d} pending! "
            f"Customer: {customer_name}, Amount: Rs.{amount:.0f}. "
            f"Please confirm via WhatsApp or dashboard."
        )
        return await self.send_sms(owner_phone, message)

    async def _send_via_msg91(
        self,
        phone: str,
        message: str,
    ) -> tuple[bool, Optional[str]]:
        """Send SMS via MSG91."""
        auth_key = getattr(settings, 'MSG91_AUTH_KEY', None)
        sender_id = getattr(settings, 'MSG91_SENDER_ID', 'LAUNDRY')

        if not auth_key:
            logger.warning("MSG91 auth key not configured")
            return False, "MSG91 not configured"

        url = "https://api.msg91.com/api/v5/flow/"

        # For template-based SMS (recommended for India)
        template_id = getattr(settings, 'MSG91_TEMPLATE_ID', None)

        if template_id:
            # Template-based sending
            payload = {
                "template_id": template_id,
                "recipients": [
                    {
                        "mobiles": phone.replace("+", ""),
                        "message": message,
                    }
                ]
            }
        else:
            # Direct SMS (may require DLT registration in India)
            url = "https://api.msg91.com/api/v2/sendsms"
            payload = {
                "sender": sender_id,
                "route": "4",  # Transactional
                "country": "91",
                "sms": [
                    {
                        "message": message,
                        "to": [phone.replace("+91", "")]
                    }
                ]
            }

        headers = {
            "authkey": auth_key,
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)

            if response.status_code == 200:
                result = response.json()
                return True, result.get("request_id", "sent")
            else:
                logger.error(f"MSG91 error: {response.text}")
                return False, response.text

    async def _send_via_twilio(
        self,
        phone: str,
        message: str,
    ) -> tuple[bool, Optional[str]]:
        """Send SMS via Twilio."""
        account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', None)
        auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', None)
        from_number = getattr(settings, 'TWILIO_SMS_NUMBER', None)

        if not all([account_sid, auth_token, from_number]):
            logger.warning("Twilio credentials not configured")
            return False, "Twilio not configured"

        url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"

        data = {
            "From": from_number,
            "To": phone,
            "Body": message,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                data=data,
                auth=(account_sid, auth_token),
            )

            if response.status_code in (200, 201):
                result = response.json()
                return True, result.get("sid")
            else:
                logger.error(f"Twilio error: {response.text}")
                return False, response.text

    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number to E.164 format."""
        # Remove spaces and dashes
        phone = phone.replace(" ", "").replace("-", "")

        # Add country code if missing
        if not phone.startswith("+"):
            if phone.startswith("91"):
                phone = f"+{phone}"
            else:
                phone = f"+91{phone[-10:]}"

        return phone


# Singleton instance
_sms_service: Optional[SMSService] = None


def get_sms_service() -> SMSService:
    """Get or create SMS service instance."""
    global _sms_service
    if _sms_service is None:
        _sms_service = SMSService()
    return _sms_service
