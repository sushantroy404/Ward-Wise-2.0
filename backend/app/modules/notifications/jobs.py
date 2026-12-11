"""Background job handlers for Notifications: batch digests and push/email channel dispatch.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.modules.notifications.channels import (
    NotificationChannelRegistry,
    get_channel_registry,
)
from app.modules.notifications.models import Notification
from app.modules.notifications.repository import NotificationRepository
from app.services.p2_contracts import JobDTO, JobQueueProtocol

logger = logging.getLogger(__name__)

JOB_NOTIFICATION_DIGEST = "engagement.notifications.digest"
JOB_CHANNEL_DISPATCH = "engagement.notifications.channel_dispatch"


def handle_notification_digest(
    job: JobDTO,
    session: Session,
    channel_registry: NotificationChannelRegistry | None = None,
) -> dict[str, Any]:
    """Compile and persist a digest/batch notification for a citizen.

    Payload:
    - recipient_id: str
    - digest_type: str (e.g. "daily", "weekly", "community_batch")
    - items: list[dict] (optional list of activity summaries)
    - summary: str (optional human-readable text)
    """
    recipient_id: str = job.payload["recipient_id"]
    digest_type: str = job.payload.get("digest_type", "daily")
    items: list[dict[str, Any]] = job.payload.get("items", [])
    custom_summary: str | None = job.payload.get("summary")

    repo = NotificationRepository(session)

    # Check if a digest notification was already created for this target_id in the last 24h
    target_id = f"digest-{digest_type}-{recipient_id}"
    existing = repo.find_recent_unread(
        recipient_id=recipient_id,
        type="notification.digest",
        target_type="digest",
        target_id=target_id,
        since=job.created_at - timedelta(hours=24),
    )
    if existing:
        return {
            "status": "skipped",
            "reason": "already_exists",
            "notification_id": existing.id,
        }

    summary_text = custom_summary or f"You have {len(items)} new updates in your ward."
    notif = Notification(
        id=f"notif-digest-{uuid.uuid4().hex[:12]}",
        recipient_id=recipient_id,
        type="notification.digest",
        actor_id="system",
        target_type="digest",
        target_id=target_id,
        payload={
            "digest_type": digest_type,
            "item_count": len(items),
            "summary": summary_text,
            "items": items,
        },
        actor_name="WardWise Civic Digest",
        message_middle=summary_text,
        target_to="/notifications",
    )
    repo.create(notif)
    session.flush()

    return {
        "status": "created",
        "notification_id": notif.id,
        "recipient_id": recipient_id,
        "item_count": len(items),
    }


def handle_channel_dispatch(
    job: JobDTO,
    channel_registry: NotificationChannelRegistry,
) -> dict[str, Any]:
    """Dispatch an external notification across specified channels (push/email).

    Payload:
    - notification_id: str
    - recipient_id: str
    - channels: list[str] (e.g. ["push", "email"])
    - title: str
    - body: str
    - data: dict
    """
    notification_id: str = job.payload["notification_id"]
    recipient_id: str = job.payload["recipient_id"]
    channels: list[str] = job.payload.get("channels", ["push"])
    title: str = job.payload.get("title", "WardWise Update")
    body: str = job.payload.get("body", "")
    data: dict[str, Any] = job.payload.get("data", {})

    dispatched = []
    for ch_name in channels:
        # Will raise ValueError or channel-specific Exception on failure, triggering JobQueue retry
        success = channel_registry.send(ch_name, recipient_id, title, body, data)
        if not success:
            raise RuntimeError(f"Channel '{ch_name}' failed to deliver notification {notification_id}")
        dispatched.append(ch_name)

    return {
        "notification_id": notification_id,
        "recipient_id": recipient_id,
        "channels": dispatched,
    }


def register_notification_jobs(
    job_queue: JobQueueProtocol,
    get_session: Callable[[], Session],
    channel_registry: NotificationChannelRegistry | None = None,
) -> None:
    """Register notification job handlers on the JobQueue."""
    registry = channel_registry or get_channel_registry()

    def _digest_wrapper(job: JobDTO) -> Any:
        session = get_session()
        try:
            res = handle_notification_digest(job, session, registry)
            session.commit()
            return res
        except Exception:
            session.rollback()
            raise

    def _dispatch_wrapper(job: JobDTO) -> Any:
        return handle_channel_dispatch(job, registry)

    job_queue.register_handler(JOB_NOTIFICATION_DIGEST, _digest_wrapper)
    job_queue.register_handler(JOB_CHANNEL_DISPATCH, _dispatch_wrapper)
