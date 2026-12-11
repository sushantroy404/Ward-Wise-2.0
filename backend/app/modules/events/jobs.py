"""Background job handlers for Events: reminders and waitlist promotion processing.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.events.models import Event, EventRSVP
from app.modules.events.repository import EventRepository
from app.modules.notifications.models import Notification
from app.modules.notifications.repository import NotificationRepository
from app.services.p2_contracts import JobDTO, JobQueueProtocol

logger = logging.getLogger(__name__)

JOB_EVENT_REMINDER = "engagement.events.remind"
JOB_WAITLIST_PROMOTION = "engagement.events.process_waitlist"


def handle_event_reminder(
    job: JobDTO,
    session: Session,
) -> dict[str, Any]:
    """Dispatch scheduled 24h or 1h reminders to all confirmed event attendees.

    Payload:
    - event_id: str
    - window: str ("24h" or "1h")
    - custom_message: str (optional)
    """
    event_id: str = job.payload["event_id"]
    window: str = job.payload.get("window", "24h")

    event_repo = EventRepository(session)
    notif_repo = NotificationRepository(session)

    event = event_repo.get_by_id(event_id)
    if not event or event.status == "cancelled":
        return {"status": "skipped", "reason": "event_missing_or_cancelled"}

    # Find confirmed attendees
    rsvps = event_repo.list_rsvps_for_event(event_id, status="going")
    reminded_users: list[str] = []

    for rsvp in rsvps:
        target_id = f"{event.id}-{window}"
        # Idempotency check: don't create multiple reminders for the same window & attendee within 7 days
        existing = notif_repo.find_recent_unread(
            recipient_id=rsvp.user_id,
            type="reminder.due",
            target_type="event",
            target_id=target_id,
            since=job.created_at - timedelta(days=7),
        )
        if existing:
            continue

        # Check notification preference
        pref = notif_repo.get_preference(rsvp.user_id)
        if pref and not pref.civic_and_event_reminders:
            continue

        starts_str = event.starts_at.strftime("%I:%M %p") if event.starts_at else ""
        message = f"Reminder: '{event.title}' starts in {window} at {event.venue or event.location} ({starts_str})."
        notif = Notification(
            id=f"notif-remind-{uuid.uuid4().hex[:12]}",
            recipient_id=rsvp.user_id,
            type="reminder.due",
            actor_id=event.organizer_user_id,
            target_type="event",
            target_id=target_id,
            payload={
                "event_id": event.id,
                "title": event.title,
                "window": window,
                "starts_at": event.starts_at.isoformat() if event.starts_at else None,
                "message": message,
            },
            actor_name=event.organizer_name or "Event Organizer",
            message_middle=message,
            target_to=f"/events/{event.slug or event.id}",
        )
        notif_repo.create(notif)
        reminded_users.append(rsvp.user_id)

    session.flush()
    return {
        "status": "completed",
        "event_id": event_id,
        "window": window,
        "reminded_count": len(reminded_users),
        "reminded_users": reminded_users,
    }


def handle_waitlist_promotion(
    job: JobDTO,
    session: Session,
) -> dict[str, Any]:
    """Promote waitlisted attendees into confirmed slots when capacity frees up.

    Payload:
    - event_id: str
    - slots: int (number of spots to open, default 1)
    """
    event_id: str = job.payload["event_id"]
    slots: int = int(job.payload.get("slots", 1))

    event_repo = EventRepository(session)
    notif_repo = NotificationRepository(session)

    event = event_repo.get_by_id(event_id)
    if not event or event.status == "cancelled" or not event.capacity:
        return {"status": "skipped", "reason": "not_applicable"}

    # Available spots based on current going count
    available = max(0, event.capacity - event.going_count)
    if available <= 0 and slots > 0:
        # If open slots explicitly provided, honor up to slots
        available = slots

    promoted_users: list[str] = []
    while available > 0:
        candidate = event_repo.get_next_waitlisted(event.id)
        if not candidate:
            break

        candidate.status = "going"
        candidate.waitlist_position = None
        event_repo.update_rsvp(candidate)
        promoted_users.append(candidate.user_id)
        available -= 1

        # Send promotion notification
        notif = Notification(
            id=f"notif-waitlist-{uuid.uuid4().hex[:12]}",
            recipient_id=candidate.user_id,
            type="event.waitlist_promoted",
            actor_id="system",
            target_type="event",
            target_id=event.id,
            payload={
                "event_id": event.id,
                "title": event.title,
                "message": f"Good news! A spot opened up for '{event.title}'. You are now attending.",
            },
            actor_name="WardWise Events",
            message_middle=f"A spot opened up for '{event.title}'! You are now confirmed.",
            target_to=f"/events/{event.slug or event.id}",
        )
        notif_repo.create(notif)

    # Re-index remaining waitlist positions
    waitlisted = list(
        session.scalars(
            select(EventRSVP)
            .where(EventRSVP.event_id == event.id, EventRSVP.status == "waitlist")
            .order_by(EventRSVP.created_at.asc())
        ).all()
    )
    for idx, w in enumerate(waitlisted, start=1):
        w.waitlist_position = idx
        session.add(w)

    event_repo.recompute_and_save_counts(event)
    session.flush()

    return {
        "status": "completed",
        "event_id": event_id,
        "promoted_count": len(promoted_users),
        "promoted_users": promoted_users,
    }


def register_event_jobs(
    job_queue: JobQueueProtocol,
    get_session: Callable[[], Session],
) -> None:
    """Register event reminder and waitlist processing job handlers."""

    def _remind_wrapper(job: JobDTO) -> Any:
        session = get_session()
        try:
            res = handle_event_reminder(job, session)
            session.commit()
            return res
        except Exception:
            session.rollback()
            raise

    def _waitlist_wrapper(job: JobDTO) -> Any:
        session = get_session()
        try:
            res = handle_waitlist_promotion(job, session)
            session.commit()
            return res
        except Exception:
            session.rollback()
            raise

    job_queue.register_handler(JOB_EVENT_REMINDER, _remind_wrapper)
    job_queue.register_handler(JOB_WAITLIST_PROMOTION, _waitlist_wrapper)
