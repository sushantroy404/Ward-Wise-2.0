"""Notification domain service and trigger helpers.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.notification import Notification, NotificationPreference
from app.schemas.notification import (
    NotificationFilter,
    NotificationItemOut,
    NotificationPreferencesOut,
    NotificationPreferencesUpdate,
    NotificationsPayloadOut,
    NotificationTriggerCreate,
)
from app.services.p2_contracts import (
    NotificationDeliveryEvent,
    NotificationDispatcherProtocol,
)


_RECENT_WINDOW = timedelta(hours=24)

_PREFERENCE_BY_CATEGORY = {
    "announcement": "pinned_announcements",
    "comment": "replies_and_reactions",
    "reaction": "replies_and_reactions",
    "follow": "replies_and_reactions",
    "event": "civic_and_event_reminders",
    "grievance": "civic_and_event_reminders",
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _to_item_out(item: Notification, now: datetime) -> NotificationItemOut:
    group = "new" if (now - _as_aware_utc(item.created_at)) <= _RECENT_WINDOW else "earlier"
    return NotificationItemOut(
        id=item.id,
        group=group,  # type: ignore[arg-type]
        category=item.category,  # type: ignore[arg-type]
        actor_name=item.actor_name,
        actor_avatar_url=item.actor_avatar_url,
        message_prefix=item.message_prefix,
        actor_label=item.actor_label,
        message_middle=item.message_middle,
        context_label=item.context_label,
        message_suffix=item.message_suffix,
        target_to=item.target_to,
        is_read=item.is_read,
        created_at=item.created_at,
    )


def get_or_create_preferences(db: Session, user_id: str) -> NotificationPreference:
    """Return existing NotificationPreference for user or create defaults."""
    pref = db.scalar(
        select(NotificationPreference).where(NotificationPreference.user_id == user_id)
    )
    if pref is None:
        pref = NotificationPreference(user_id=user_id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def update_preferences(
    db: Session, user_id: str, payload: NotificationPreferencesUpdate
) -> NotificationPreferencesOut:
    """Update per-user notification category preferences."""
    pref = get_or_create_preferences(db, user_id)
    for field in ("pinned_announcements", "replies_and_reactions", "civic_and_event_reminders"):
        value = getattr(payload, field)
        if value is not None:
            setattr(pref, field, value)
    db.add(pref)
    db.commit()
    db.refresh(pref)
    return NotificationPreferencesOut.model_validate(pref)


def emit_notification(
    db: Session,
    trigger: NotificationTriggerCreate,
    *,
    dispatcher: NotificationDispatcherProtocol | None = None,
    commit: bool = True,
) -> Notification | None:
    """Persist a notification if allowed by user preferences and enqueue delivery.

    Skips self-notifications when actor_user_id == recipient_user_id.
    """
    if trigger.actor_user_id and trigger.actor_user_id == trigger.recipient_user_id:
        return None

    pref = db.scalar(
        select(NotificationPreference).where(
            NotificationPreference.user_id == trigger.recipient_user_id
        )
    )
    if pref is not None:
        pref_field = _PREFERENCE_BY_CATEGORY.get(trigger.category)
        if pref_field and not getattr(pref, pref_field, True):
            return None

    notif = Notification(
        recipient_user_id=trigger.recipient_user_id,
        category=trigger.category,
        actor_user_id=trigger.actor_user_id,
        actor_name=trigger.actor_name,
        actor_avatar_url=trigger.actor_avatar_url,
        message_prefix=trigger.message_prefix,
        actor_label=trigger.actor_label,
        message_middle=trigger.message_middle,
        context_label=trigger.context_label,
        message_suffix=trigger.message_suffix,
        target_to=trigger.target_to,
    )
    db.add(notif)
    if commit:
        db.commit()
        db.refresh(notif)
    else:
        db.flush()

    if dispatcher is not None:
        # TODO(contract: notification_dispatcher v1): Enqueue async delivery via Person 1 infra.
        dispatcher.dispatch(
            NotificationDeliveryEvent(
                notification_id=notif.id,
                recipient_user_id=notif.recipient_user_id,
                category=notif.category,
                payload={"target_to": notif.target_to},
            )
        )
    return notif


def list_notifications(
    db: Session,
    user_id: str,
    *,
    filter_by: NotificationFilter = "all",
    limit: int = 50,
    offset: int = 0,
) -> NotificationsPayloadOut:
    """Fetch user notifications with optional category/unread filter and preferences."""
    stmt = (
        select(Notification)
        .where(Notification.recipient_user_id == user_id)
        .order_by(Notification.created_at.desc())
    )
    if filter_by == "unread":
        stmt = stmt.where(Notification.is_read.is_(False))
    elif filter_by == "communities":
        stmt = stmt.where(Notification.category.in_(("comment", "announcement", "reaction", "follow")))
    elif filter_by == "civic-events":
        stmt = stmt.where(Notification.category.in_(("event", "grievance")))

    rows = db.scalars(stmt.offset(offset).limit(limit)).all()
    unread_rows = db.scalars(
        select(Notification.id).where(
            Notification.recipient_user_id == user_id,
            Notification.is_read.is_(False),
        )
    ).all()
    pref = get_or_create_preferences(db, user_id)
    now = _utcnow()
    return NotificationsPayloadOut(
        items=[_to_item_out(row, now) for row in rows],
        unread_count=len(unread_rows),
        preferences=NotificationPreferencesOut.model_validate(pref),
    )


def mark_notification_read(db: Session, user_id: str, notification_id: str) -> NotificationItemOut:
    """Mark a single notification as read."""
    notif = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_user_id == user_id,
        )
    )
    if notif is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    if not notif.is_read:
        notif.is_read = True
        notif.read_at = _utcnow()
        db.add(notif)
        db.commit()
        db.refresh(notif)
    return _to_item_out(notif, _utcnow())


def mark_all_notifications_read(db: Session, user_id: str) -> int:
    """Mark all unread notifications for the user as read; returns updated count."""
    now = _utcnow()
    result = db.execute(
        update(Notification)
        .where(
            Notification.recipient_user_id == user_id,
            Notification.is_read.is_(False),
        )
        .values(is_read=True, read_at=now)
    )
    db.commit()
    return int(result.rowcount or 0)
