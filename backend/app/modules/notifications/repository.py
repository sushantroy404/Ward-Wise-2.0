"""Database repository for Notifications and Notification Preferences.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import func, select, update, delete, or_
from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification, NotificationPreference


class NotificationRepository:
    """Encapsulates all persistence operations for the Notification domain."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, notification: Notification) -> Notification:
        self.session.add(notification)
        self.session.flush()
        return notification

    def get_by_id(self, notification_id: str) -> Notification | None:
        return self.session.get(Notification, notification_id)

    def update(self, notification: Notification) -> Notification:
        self.session.add(notification)
        self.session.flush()
        return notification

    def list_by_recipient(
        self,
        recipient_id: str,
        *,
        cursor_created_at: datetime | None = None,
        limit: int = 20,
        unread_only: bool = False,
    ) -> Sequence[Notification]:
        """Fetch notifications with cursor pagination (keyset pagination on created_at)."""
        stmt = select(Notification).where(Notification.recipient_id == recipient_id)

        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))

        if cursor_created_at is not None:
            stmt = stmt.where(Notification.created_at < cursor_created_at)

        stmt = stmt.order_by(Notification.created_at.desc()).limit(limit)
        return self.session.scalars(stmt).all()

    def mark_as_read(self, notification_id: str, recipient_id: str) -> Notification | None:
        stmt = select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_id == recipient_id,
        )
        notif = self.session.scalar(stmt)
        if notif and not notif.is_read:
            notif.is_read = True
            notif.read_at = datetime.now(timezone.utc)
            self.session.add(notif)
            self.session.flush()
        return notif

    def mark_all_as_read(self, recipient_id: str) -> int:
        now = datetime.now(timezone.utc)
        stmt = (
            update(Notification)
            .where(Notification.recipient_id == recipient_id, Notification.is_read.is_(False))
            .values(is_read=True, read_at=now)
        )
        result = self.session.execute(stmt)
        self.session.flush()
        return result.rowcount

    def get_unread_count(self, recipient_id: str) -> int:
        stmt = (
            select(func.count())
            .select_from(Notification)
            .where(Notification.recipient_id == recipient_id, Notification.is_read.is_(False))
        )
        return self.session.scalar(stmt) or 0

    def find_recent_unread(
        self,
        *,
        recipient_id: str,
        type: str,
        target_type: str,
        target_id: str,
        since: datetime,
    ) -> Notification | None:
        """Find an unread notification matching the deduplication/grouping criteria."""
        stmt = (
            select(Notification)
            .where(
                Notification.recipient_id == recipient_id,
                Notification.type == type,
                Notification.target_type == target_type,
                Notification.target_id == target_id,
                Notification.is_read.is_(False),
                Notification.created_at >= since,
            )
            .order_by(Notification.created_at.desc())
            .limit(1)
        )
        return self.session.scalar(stmt)

    def find_by_target(
        self,
        *,
        recipient_id: str,
        target_type: str,
        target_id: str,
    ) -> Notification | None:
        """Find an existing notification for a recipient and target, read or unread."""
        stmt = (
            select(Notification)
            .where(
                Notification.recipient_id == recipient_id,
                Notification.target_type == target_type,
                Notification.target_id == target_id,
            )
            .order_by(Notification.created_at.desc())
            .limit(1)
        )
        return self.session.scalar(stmt)

    def delete_by_target(
        self,
        *,
        target_type: str,
        target_id: str,
    ) -> int:
        """Delete all notifications for a given target_type and target_id (or deadline prefix)."""
        stmt = delete(Notification).where(
            Notification.target_type == target_type,
            or_(
                Notification.target_id == target_id,
                Notification.target_id.like(f"deadline-{target_id}%"),
            ),
        )
        res = self.session.execute(stmt)
        self.session.flush()
        return res.rowcount

    def get_preference(self, user_id: str) -> NotificationPreference | None:
        stmt = select(NotificationPreference).where(NotificationPreference.user_id == user_id)
        return self.session.scalar(stmt)

    def upsert_preference(
        self,
        user_id: str,
        *,
        pinned_announcements: bool | None = None,
        replies_and_reactions: bool | None = None,
        civic_and_event_reminders: bool | None = None,
        email_enabled: bool | None = None,
        push_enabled: bool | None = None,
    ) -> NotificationPreference:
        pref = self.get_preference(user_id)
        if not pref:
            pref = NotificationPreference(user_id=user_id)
            self.session.add(pref)

        if pinned_announcements is not None:
            pref.pinned_announcements = pinned_announcements
        if replies_and_reactions is not None:
            pref.replies_and_reactions = replies_and_reactions
        if civic_and_event_reminders is not None:
            pref.civic_and_event_reminders = civic_and_event_reminders
        if email_enabled is not None:
            pref.email_enabled = email_enabled
        if push_enabled is not None:
            pref.push_enabled = push_enabled

        self.session.flush()
        return pref
