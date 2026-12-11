"""Notification channels for push, email, and external delivery.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Protocol


class NotificationChannel(Protocol):
    """Protocol defining external delivery channels."""

    name: str

    def send(
        self,
        recipient_id: str,
        title: str,
        body: str,
        data: dict[str, Any],
    ) -> bool: ...


class PushNotificationChannel:
    """Push notification delivery channel (WebPush / FCM)."""

    name = "push"

    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    def send(
        self,
        recipient_id: str,
        title: str,
        body: str,
        data: dict[str, Any],
    ) -> bool:
        self.sent.append({
            "recipient_id": recipient_id,
            "title": title,
            "body": body,
            "data": data,
            "channel": self.name,
            "sent_at": datetime.now(timezone.utc),
        })
        return True


class EmailNotificationChannel:
    """Transactional email notification delivery channel."""

    name = "email"

    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    def send(
        self,
        recipient_id: str,
        title: str,
        body: str,
        data: dict[str, Any],
    ) -> bool:
        self.sent.append({
            "recipient_id": recipient_id,
            "title": title,
            "body": body,
            "data": data,
            "channel": self.name,
            "sent_at": datetime.now(timezone.utc),
        })
        return True


class NotificationChannelRegistry:
    """Registry maintaining active notification delivery channels."""

    def __init__(self) -> None:
        self._channels: dict[str, NotificationChannel] = {
            "push": PushNotificationChannel(),
            "email": EmailNotificationChannel(),
        }

    def register(self, channel: NotificationChannel) -> None:
        self._channels[channel.name] = channel

    def get(self, name: str) -> NotificationChannel | None:
        return self._channels.get(name)

    def send(
        self,
        channel_name: str,
        recipient_id: str,
        title: str,
        body: str,
        data: dict[str, Any],
    ) -> bool:
        channel = self._channels.get(channel_name)
        if not channel:
            raise ValueError(f"Unknown notification channel: '{channel_name}'")
        return channel.send(recipient_id, title, body, data)


_global_registry = NotificationChannelRegistry()


def get_channel_registry() -> NotificationChannelRegistry:
    return _global_registry
