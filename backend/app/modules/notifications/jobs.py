"""Idempotent engagement job handlers (reminders, digests, channel dispatch, waitlist) and community_media policy."""

import logging
from typing import Any, Dict, List, Optional, Protocol
from sqlalchemy import select

from backend.app.modules.notifications.models import Notification, NotificationType
from backend.app.modules.notifications.schemas import NotificationCreate
from backend.app.modules.notifications.service import NotificationService
from backend.app.services.job_queue import job_handler_registry
from backend.app.services.storage_service import storage_policy_registry

logger = logging.getLogger("wardwise.engagement.jobs")


class NotificationChannel(Protocol):
    """Interface for out-of-band notification delivery (push / email)."""

    async def send_push(self, user_id: str, title: str, body: str, data: Optional[Dict[str, Any]] = None) -> bool: ...
    async def send_email(self, user_id: str, subject: str, body: str) -> bool: ...


class LoggingNotificationChannel:
    """Default channel implementation logging dispatches until push/SMTP providers are wired."""

    async def send_push(self, user_id: str, title: str, body: str, data: Optional[Dict[str, Any]] = None) -> bool:
        logger.info(f"[Push] user={user_id} title={title}")
        return True

    async def send_email(self, user_id: str, subject: str, body: str) -> bool:
        logger.info(f"[Email] user={user_id} subject={subject}")
        return True


async def community_media_auth_check(actor: Any, record: Optional[Any] = None) -> bool:
    """Authorization check for community_media:
    - Owner or staff/admin always allowed.
    - If record is marked private (e.g. via owner_id check), deny anonymous or non-owners.
    """
    if actor is None:
        return False
    if getattr(actor, "is_system", False):
        return True
    role = getattr(actor, "role", None)
    role_val = getattr(role, "value", str(role)).lower() if role else ""
    if role_val in {"admin", "super_admin", "municipality_admin"}:
        return True
    if record is None:
        return True
    return str(getattr(actor, "id", "")) == str(getattr(record, "owner_id", ""))


class EngagementJobHandlers:
    """Idempotent handlers for event reminders, digests, channel dispatch, and waitlist promotion."""

    def __init__(
        self,
        session_factory: Any,
        channel: Optional[NotificationChannel] = None,
    ) -> None:
        self.session_factory = session_factory
        self.channel = channel or LoggingNotificationChannel()

    async def handle_event_reminder(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Send 24h or 1h event reminder idempotently."""
        event_id = payload["event_id"]
        user_id = payload["user_id"]
        window = payload.get("window", "24h")
        event_title = payload.get("event_title", "Upcoming Event")
        group_key = f"event:{event_id}:reminder:{window}:{user_id}"

        async with self.session_factory() as db:
            # Idempotency check: if notification with this group_key already exists, do not duplicate
            existing = await db.execute(
                select(Notification).where(
                    Notification.recipient_id == user_id,
                    Notification.group_key == group_key,
                )
            )
            if existing.scalar_one_or_none():
                return {"status": "duplicate_skipped", "group_key": group_key}

            svc = NotificationService(db)
            notif = await svc.create_notification(
                NotificationCreate(
                    recipient_id=user_id,
                    type=NotificationType.EVENT_ANNOUNCEMENT,
                    target_type="event",
                    target_id=event_id,
                    payload={
                        "event_title": event_title,
                        "window": window,
                        "message": f"Reminder: '{event_title}' starts in {window}.",
                    },
                    group_key=group_key,
                )
            )
            await db.commit()
            return {"status": "created", "notification_id": notif.id}

    async def handle_digest_batch(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Create a digest/batch notification idempotently."""
        user_id = payload["user_id"]
        digest_key = payload["digest_key"]
        items_count = int(payload.get("items_count", 0))

        async with self.session_factory() as db:
            existing = await db.execute(
                select(Notification).where(
                    Notification.recipient_id == user_id,
                    Notification.group_key == digest_key,
                )
            )
            if existing.scalar_one_or_none():
                return {"status": "duplicate_skipped", "group_key": digest_key}

            svc = NotificationService(db)
            notif = await svc.create_notification(
                NotificationCreate(
                    recipient_id=user_id,
                    type=NotificationType.SYSTEM_ALERT,
                    target_type="digest",
                    target_id=digest_key,
                    payload={"items_count": items_count, "message": f"You have {items_count} new updates."},
                    group_key=digest_key,
                )
            )
            await db.commit()
            return {"status": "created", "notification_id": notif.id}

    async def handle_dispatch_channel(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatch push or email via NotificationChannel interface."""
        channel_type = payload.get("channel", "push")
        user_id = payload["user_id"]
        title = payload.get("title", "WardWise Notification")
        body = payload.get("body", "")

        if channel_type == "email":
            ok = await self.channel.send_email(user_id, title, body)
        else:
            ok = await self.channel.send_push(user_id, title, body, payload.get("data"))
        return {"dispatched": ok, "channel": channel_type}

    async def handle_waitlist_promotion(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Process waitlist promotion notification idempotently."""
        event_id = payload["event_id"]
        user_id = payload["user_id"]
        event_title = payload.get("event_title", "Event")
        group_key = f"event:{event_id}:waitlist_promoted:{user_id}"

        async with self.session_factory() as db:
            existing = await db.execute(
                select(Notification).where(
                    Notification.recipient_id == user_id,
                    Notification.group_key == group_key,
                )
            )
            if existing.scalar_one_or_none():
                return {"status": "duplicate_skipped", "group_key": group_key}

            svc = NotificationService(db)
            notif = await svc.create_notification(
                NotificationCreate(
                    recipient_id=user_id,
                    type=NotificationType.EVENT_WAITLIST_PROMOTED,
                    target_type="event",
                    target_id=event_id,
                    payload={
                        "event_title": event_title,
                        "message": f"A spot opened up! You are now confirmed for '{event_title}'.",
                    },
                    group_key=group_key,
                )
            )
            await db.commit()
            return {"status": "created", "notification_id": notif.id}


def register_engagement_jobs_and_policies(handlers: Optional[EngagementJobHandlers] = None) -> None:
    """Register community_media storage policy and engagement job handlers."""
    storage_policy_registry.register(
        purpose="community_media",
        allowed_mimes={"image/png", "image/jpeg", "image/webp"},
        max_size_bytes=10 * 1024 * 1024,
        auth_check=community_media_auth_check,
    )
    if handlers is not None:
        job_handler_registry.register("events.send_reminder", handlers.handle_event_reminder)
        job_handler_registry.register("notifications.send_digest", handlers.handle_digest_batch)
        job_handler_registry.register("notifications.dispatch_channel", handlers.handle_dispatch_channel)
        job_handler_registry.register("events.process_waitlist_promotion", handlers.handle_waitlist_promotion)
