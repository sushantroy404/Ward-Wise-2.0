"""Business logic for Notifications, User Preferences, De-duplication, and Keyset Pagination.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Sequence
from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.notifications.repository import NotificationRepository
from app.services.p2_contracts import (
    NotificationDeliveryEvent,
    NotificationDispatcherProtocol,
    get_notification_dispatcher,
)


class NotificationService:
    """Provides notification creation, de-duplication, cursor pagination, and preference checks."""

    def __init__(
        self,
        session: Session,
        dispatcher: NotificationDispatcherProtocol | None = None,
    ) -> None:
        self.session = session
        self.repo = NotificationRepository(session)
        self.dispatcher = dispatcher or get_notification_dispatcher()

    def create_notification(
        self,
        *,
        recipient_id: str,
        type: str,
        actor_id: str | None = None,
        actor_name: str | None = None,
        actor_avatar_url: str | None = None,
        actor_label: str | None = None,
        target_type: str | None = None,
        target_id: str | None = None,
        message_prefix: str | None = None,
        message_middle: str = "",
        context_label: str | None = None,
        message_suffix: str | None = None,
        target_to: str = "/notifications",
        payload: dict[str, Any] | None = None,
        grouping_window_seconds: int = 3600,
        idempotent: bool = False,
    ) -> Notification | None:
        """Create or group a notification respecting user preferences and de-duplication rules."""
        # 1. Preference check
        pref = self.repo.get_preference(recipient_id)
        if pref:
            if type in ("event", "civic", "grievance") and not pref.civic_and_event_reminders:
                return None
            if type in ("social", "reaction", "reply") and not pref.replies_and_reactions:
                return None
            if type == "announcement" and not pref.pinned_announcements:
                return None

        # 2. Idempotent target delivery check (safe against re-delivery of notice/event alerts)
        if (
            idempotent
            or type in ("civic", "grievance")
            or target_type in ("notice", "grievance")
        ) and target_type and target_id:
            existing_target = self.repo.find_by_target(
                recipient_id=recipient_id,
                target_type=target_type,
                target_id=target_id,
            )
            if existing_target:
                return existing_target

        now = datetime.now(timezone.utc)
        clean_payload = dict(payload or {})
        if actor_name:
            clean_payload.setdefault("actors", [actor_name])
        clean_payload.setdefault("group_count", 1)

        # 3. De-duplication and grouping rule
        # If an unread notification exists for the same target & type within the grouping window,
        # collapse and bump it instead of generating duplicate noise.
        if grouping_window_seconds > 0 and target_type and target_id:
            since = now - timedelta(seconds=grouping_window_seconds)
            existing = self.repo.find_recent_unread(
                recipient_id=recipient_id,
                type=type,
                target_type=target_type,
                target_id=target_id,
                since=since,
            )
            if existing:
                existing_payload = dict(existing.payload or {})
                count = existing_payload.get("group_count", 1) + 1
                actors = list(existing_payload.get("actors", []))
                if actor_name and actor_name not in actors:
                    actors.append(actor_name)
                existing_payload["group_count"] = count
                existing_payload["actors"] = actors

                existing.payload = existing_payload
                if len(actors) > 1:
                    existing.message_middle = (
                        f"{actors[0]} and {len(actors) - 1} others reacted to your {target_type}"
                    )
                existing.created_at = now
                self.repo.update(existing)
                return existing

        # 3. Create fresh notification
        notif = Notification(
            recipient_id=recipient_id,
            type=type,
            actor_id=actor_id,
            actor_name=actor_name,
            actor_avatar_url=actor_avatar_url,
            actor_label=actor_label,
            target_type=target_type,
            target_id=target_id,
            message_prefix=message_prefix,
            message_middle=message_middle,
            context_label=context_label,
            message_suffix=message_suffix,
            target_to=target_to,
            payload=clean_payload,
            created_at=now,
        )
        saved = self.repo.create(notif)

        # 4. Dispatch async delivery event to Person 1's worker stub
        # TODO(contract: notification_dispatcher v1): Dispatches to background queue
        if self.dispatcher:
            self.dispatcher.dispatch(
                NotificationDeliveryEvent(
                    notification_id=saved.id,
                    recipient_user_id=saved.recipient_id,
                    category=saved.type,
                    payload=clean_payload,
                )
            )

        return saved

    def list_notifications(
        self,
        recipient_id: str,
        *,
        cursor: str | None = None,
        limit: int = 20,
        unread_only: bool = False,
    ) -> dict[str, Any]:
        """Fetch paginated notifications using keyset cursor pagination on created_at."""
        cursor_dt = None
        if cursor:
            try:
                cursor_dt = datetime.fromisoformat(cursor)
            except ValueError:
                cursor_dt = None

        items = self.repo.list_by_recipient(
            recipient_id=recipient_id,
            cursor_created_at=cursor_dt,
            limit=limit + 1,
            unread_only=unread_only,
        )

        has_more = len(items) > limit
        result_items = items[:limit]
        next_cursor = result_items[-1].created_at.isoformat() if has_more and result_items else None
        unread_count = self.repo.get_unread_count(recipient_id)

        return {
            "items": result_items,
            "next_cursor": next_cursor,
            "has_more": has_more,
            "unread_count": unread_count,
        }

    def mark_as_read(self, notification_id: str, recipient_id: str) -> Notification | None:
        return self.repo.mark_as_read(notification_id, recipient_id)

    def mark_all_as_read(self, recipient_id: str) -> int:
        return self.repo.mark_all_as_read(recipient_id)

    def get_unread_count(self, recipient_id: str) -> int:
        return self.repo.get_unread_count(recipient_id)

    def get_preferences(self, user_id: str) -> NotificationPreference:
        pref = self.repo.get_preference(user_id)
        if not pref:
            pref = self.repo.upsert_preference(user_id)
        return pref

    def update_preferences(
        self,
        user_id: str,
        *,
        pinned_announcements: bool | None = None,
        replies_and_reactions: bool | None = None,
        civic_and_event_reminders: bool | None = None,
        email_enabled: bool | None = None,
        push_enabled: bool | None = None,
    ) -> NotificationPreference:
        return self.repo.upsert_preference(
            user_id,
            pinned_announcements=pinned_announcements,
            replies_and_reactions=replies_and_reactions,
            civic_and_event_reminders=civic_and_event_reminders,
            email_enabled=email_enabled,
            push_enabled=push_enabled,
        )

    def remove_notifications_for_target(
        self,
        *,
        target_type: str,
        target_id: str,
    ) -> int:
        """Remove all notifications associated with a target (e.g. withdrawn civic notice)."""
        return self.repo.delete_by_target(
            target_type=target_type,
            target_id=target_id,
        )
