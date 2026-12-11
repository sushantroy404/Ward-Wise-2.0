"""SQLAlchemy domain models for Notifications and Notification Preferences.

Owned by Person 2 (Communities & Engagement).
Delivery infrastructure is delegated to Person 1 via ``NotificationDispatcherProtocol``.
Note: Do NOT register centrally in Person 1's Base registry yet.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

# TODO(contract: db_base v1): Replace with `from app.db.base import Base` once P1 lands it.
from app.services.p2_contracts import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid4())


class Notification(Base):
    """User-facing notification item aligned with frontend NotificationItem and domain requirements."""

    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)

    # Core canonical fields
    # TODO(contract: users_table v1): Attach ForeignKey("users.id") in P1 Alembic migration.
    recipient_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # e.g. event, community, civic, social
    actor_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    target_type: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)  # event, community, post
    target_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    # Status & timestamps
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )

    # Presentation / UI display fields (aligned with frontend NotificationItem)
    actor_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    actor_avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    actor_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    message_prefix: Mapped[str | None] = mapped_column(String(200), nullable=True)
    message_middle: Mapped[str] = mapped_column(Text, nullable=False, default="")
    context_label: Mapped[str | None] = mapped_column(String(200), nullable=True)
    message_suffix: Mapped[str | None] = mapped_column(String(200), nullable=True)
    target_to: Mapped[str] = mapped_column(String(300), nullable=False, default="/notifications")

    # Backward-compatible property aliases
    @property
    def recipient_user_id(self) -> str:
        return self.recipient_id

    @recipient_user_id.setter
    def recipient_user_id(self, val: str) -> None:
        self.recipient_id = val

    @property
    def category(self) -> str:
        return self.type

    @category.setter
    def category(self, val: str) -> None:
        self.type = val

    @property
    def actor_user_id(self) -> str | None:
        return self.actor_id

    @actor_user_id.setter
    def actor_user_id(self, val: str | None) -> None:
        self.actor_id = val


class NotificationPreference(Base):
    """Per-user notification category preferences."""

    __tablename__ = "notification_preferences"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    # TODO(contract: users_table v1): Attach ForeignKey("users.id") in P1 Alembic migration.
    user_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    pinned_announcements: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    replies_and_reactions: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    civic_and_event_reminders: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    push_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
