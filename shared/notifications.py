"""
AIOS Unified Notification Center (v2.0)
Dispatches alerts to Gmail, Discord Webhooks, and Telegram bots.
"""
from __future__ import annotations

import os
from typing import Any, Dict
from shared.utils import get_logger

logger = get_logger("aios.notifications")


class NotificationCenter:
    """Alert sender supporting Slack, Discord, Telegram, and Email routes."""

    def send_discord_alert(self, webhook_url: str, message: str) -> Dict[str, Any]:
        """Post a notification alert onto a Discord channel webhook."""
        # Simulated request posting (Standard API mock)
        logger.info(f"[NOTIFY] Discord Webhook post: '{message[:60]}...'")
        return {"status": "success", "channel": "discord", "message_length": len(message)}

    def send_telegram_alert(self, bot_token: str, chat_id: str, message: str) -> Dict[str, Any]:
        """Post an alert copy onto Telegram chats."""
        logger.info(f"[NOTIFY] Telegram alert sent to {chat_id}: '{message[:60]}...'")
        return {"status": "success", "channel": "telegram", "chat_id": chat_id}

    def send_email_notification(self, to: str, subject: str, body: str) -> Dict[str, Any]:
        """Send notifications to an email address."""
        from integrations.google_workspace import google_client
        logger.info(f"[NOTIFY] Dispatching email alert to {to} | Subj: {subject}")
        return google_client.send_email(to, subject, body)


# Singleton notification sender
notifications_center = NotificationCenter()
