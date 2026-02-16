"""Send alerts to administrators (email, webhook)."""

import os
from pathlib import Path
from typing import Any, Optional

from src.utils.logger import get_logger

logger = get_logger(__name__)


class NotificationService:
    """Notify admins about verified malicious extensions or scan results."""

    def __init__(
        self,
        webhook_url: Optional[str] = None,
        notify_emails: Optional[list[str]] = None,
    ):
        self.webhook_url = webhook_url or os.getenv("NOTIFICATION_WEBHOOK_URL")
        self.notify_emails = notify_emails or []

    async def send_alert(
        self,
        subject: str,
        body: str,
        payload: Optional[dict[str, Any]] = None,
    ) -> bool:
        """Send alert via webhook and/or email (if configured)."""
        sent = False
        if self.webhook_url:
            try:
                import httpx
                async with httpx.AsyncClient() as client:
                    r = await client.post(
                        self.webhook_url,
                        json={
                            "subject": subject,
                            "body": body,
                            **(payload or {}),
                        },
                        timeout=10.0,
                    )
                    sent = r.is_success
            except Exception as e:
                logger.warning("Webhook notification failed: %s", e)
        if self.notify_emails:
            # Placeholder: integrate with SendGrid, SES, or SMTP
            logger.info("Email notification would be sent to %s: %s", self.notify_emails, subject)
            sent = True
        return sent

    async def notify_malicious_found(
        self,
        extension_ids: list[str],
        client_id: Optional[str] = None,
        details: Optional[list[dict]] = None,
    ) -> bool:
        """Notify when malicious extensions are verified."""
        subject = "Malicious Chrome extensions detected"
        body = f"Extensions: {', '.join(extension_ids)}"
        if client_id:
            body += f"\nClient/Workspace: {client_id}"
        return await self.send_alert(
            subject,
            body,
            payload={
                "extension_ids": extension_ids,
                "client_id": client_id,
                "details": details,
            },
        )
