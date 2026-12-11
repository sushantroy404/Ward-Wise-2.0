"""Database repository for Notifications and Preferences."""

from datetime import datetime, timezone
from typing import List, Optional, Sequence
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.notifications.models import Notification, NotificationPreference, NotificationType


class NotificationRepository:
    """Repository handling database access for notifications and preferences."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_notification(self, notification: Notification) -> Notification:
        """Create and flush new notification."""
        self.db.add(notification)
        await self.db.flush()
        return notification

    async def get_by_id(self, notification_id: str) -> Optional[Notification]:
        """Fetch notification by ID."""
        stmt = select(Notification).where(Notification.id == notification_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def find_existing_group(
        self, recipient_id: str, group_key: str, within_seconds: int = 3600
    ) -> Optional[Notification]:
        """Find an unread notification with the same group_key within a time window for bundling."""
        cutoff = datetime.now(timezone.utc).timestamp() - within_seconds
        stmt = (
            select(Notification)
            .where(
                Notification.recipient_id == recipient_id,
                Notification.group_key == group_key,
                Notification.read_at.is_(None),
            )
            .order_by(Notification.created_at.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        candidate = result.scalar_one_or_none()
        if candidate and candidate.created_at:
            created_ts = candidate.created_at.timestamp() if candidate.created_at.tzinfo else candidate.created_at.replace(tzinfo=timezone.utc).timestamp()
            if created_ts >= cutoff:
                return candidate
        return None

    async def list_notifications(
        self,
        recipient_id: str,
        unread_only: bool = False,
        limit: int = 20,
        cursor: Optional[str] = None,
    ) -> Sequence[Notification]:
        """List notifications with cursor pagination ordered by created_at DESC, id DESC."""
        stmt = select(Notification).where(Notification.recipient_id == recipient_id)
        if unread_only:
            stmt = stmt.where(Notification.read_at.is_(None))

        # Cursor pagination: cursor is 'created_at_iso|id'
        if cursor:
            parts = cursor.split("|")
            if len(parts) == 2:
                try:
                    cursor_time = datetime.fromisoformat(parts[0])
                    cursor_id = parts[1]
                    stmt = stmt.where(
                        (Notification.created_at < cursor_time)
                        | ((Notification.created_at == cursor_time) & (Notification.id < cursor_id))
                    )
                except ValueError:
                    pass

        stmt = stmt.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def count_unread(self, recipient_id: str) -> int:
        """Count unread notifications for a user."""
        stmt = select(func.count(Notification.id)).where(
            Notification.recipient_id == recipient_id,
            Notification.read_at.is_(None),
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def mark_as_read(self, notification_id: str, recipient_id: str) -> bool:
        """Mark a single notification as read."""
        now = datetime.now(timezone.utc)
        stmt = (
            update(Notification)
            .where(Notification.id == notification_id, Notification.recipient_id == recipient_id)
            .values(read_at=now)
        )
        res = await self.db.execute(stmt)
        await self.db.flush()
        return res.rowcount > 0

    async def mark_all_as_read(self, recipient_id: str) -> int:
        """Mark all unread notifications as read for a recipient."""
        now = datetime.now(timezone.utc)
        stmt = (
            update(Notification)
            .where(Notification.recipient_id == recipient_id, Notification.read_at.is_(None))
            .values(read_at=now)
        )
        res = await self.db.execute(stmt)
        await self.db.flush()
        return res.rowcount or 0

    # --- Preferences ---

    async def get_preferences(self, user_id: str) -> Optional[NotificationPreference]:
        """Get notification preferences for a user."""
        stmt = select(NotificationPreference).where(NotificationPreference.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_or_update_preferences(
        self, user_id: str, **kwargs
    ) -> NotificationPreference:
        """Create or update preferences."""
        prefs = await self.get_preferences(user_id)
        if not prefs:
            prefs = NotificationPreference(user_id=user_id, **kwargs)
            self.db.add(prefs)
        else:
            for k, v in kwargs.items():
                if v is not None:
                    setattr(prefs, k, v)
        await self.db.flush()
        return prefs
