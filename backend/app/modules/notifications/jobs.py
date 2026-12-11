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
from app.modules.notifications.service import NotificationService
from app.services.p2_contracts import (
    JobDTO,
    JobQueueProtocol,
    NoticeReadServiceProtocol,
    get_notice_read_service,
    get_user_lookup_service,
)

logger = logging.getLogger(__name__)

JOB_NOTIFICATION_DIGEST = "engagement.notifications.digest"
JOB_CHANNEL_DISPATCH = "engagement.notifications.channel_dispatch"
JOB_NOTICE_DEADLINE_REMINDER = "engagement.notices.deadline_reminder"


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


def handle_notice_deadline_reminder(
    job: JobDTO,
    session: Session,
    notice_read_service: NoticeReadServiceProtocol | None = None,
) -> dict[str, Any]:
    """Process a notice deadline reminder job.

    Payload:
    - notice_id: str
    - title: str (optional)
    - deadline: str (ISO format or date string)
    - days_remaining: int (e.g. 1, 3, 7)
    - recipient_user_ids: list[str] (or recipients resolved by ward)
    - status: str (must be 'published'; skip if draft or archived)
    """
    notice_id: str = job.payload["notice_id"]
    status: str = job.payload.get("status", "published")

    # Strictly never notify for unpublished drafts
    if status != "published":
        return {
            "status": "skipped",
            "reason": "notice_not_published",
            "notice_id": notice_id,
        }

    read_service = notice_read_service or get_notice_read_service()
    meta = read_service.get_notice(notice_id)
    if meta and meta.status != "published":
        return {
            "status": "skipped",
            "reason": "notice_not_published_in_p3",
            "notice_id": notice_id,
        }

    title: str = meta.title if meta else job.payload.get("title", "Civic Notice")
    days_remaining: int = job.payload.get("days_remaining", 1)
    recipients: list[str] = list(job.payload.get("recipient_user_ids") or [])

    if not recipients and meta and meta.ward_number is not None:
        user_lookup = get_user_lookup_service()
        recipients = user_lookup.list_users_by_ward(meta.ward_number)

    repo = NotificationRepository(session)
    notif_service = NotificationService(session)

    delivered_count = 0
    skipped_count = 0

    target_id = f"deadline-{notice_id}-{days_remaining}d"
    for r_id in recipients:
        # Idempotency check: verify whether notification for this milestone was already created
        existing = repo.find_recent_unread(
            recipient_id=r_id,
            type="civic",
            target_type="notice",
            target_id=target_id,
            since=job.created_at - timedelta(hours=24),
        )
        if existing:
            skipped_count += 1
            continue

        created = notif_service.create_notification(
            recipient_id=r_id,
            type="civic",
            actor_id="system",
            actor_name="Ward Office",
            target_type="notice",
            target_id=target_id,
            message_prefix="Deadline Approaching:",
            actor_label="Official Notice",
            message_middle=f"Deadline approaching for notice '{title}': {days_remaining} day(s) remaining.",
            target_to=f"/notices/{notice_id}",
            payload={
                "notice_id": notice_id,
                "days_remaining": days_remaining,
                "deadline": job.payload.get("deadline"),
                "job_id": job.id,
            },
        )
        if created:
            delivered_count += 1
        else:
            skipped_count += 1

    session.flush()
    return {
        "status": "completed",
        "notice_id": notice_id,
        "delivered_count": delivered_count,
        "skipped_count": skipped_count,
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

    def _deadline_wrapper(job: JobDTO) -> Any:
        session = get_session()
        try:
            res = handle_notice_deadline_reminder(job, session)
            session.commit()
            return res
        except Exception:
            session.rollback()
            raise

    job_queue.register_handler(JOB_NOTIFICATION_DIGEST, _digest_wrapper)
    job_queue.register_handler(JOB_CHANNEL_DISPATCH, _dispatch_wrapper)
    job_queue.register_handler(JOB_NOTICE_DEADLINE_REMINDER, _deadline_wrapper)
