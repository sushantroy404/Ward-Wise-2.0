"""Pydantic schemas for Notifications and Notification Preferences.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    recipient_id: str
    type: str
    actor_id: str | None = None
    actor_name: str | None = None
    actor_avatar_url: str | None = None
    actor_label: str | None = None
    target_type: str | None = None
    target_id: str | None = None
    message_prefix: str | None = None
    message_middle: str
    context_label: str | None = None
    message_suffix: str | None = None
    target_to: str
    payload: dict[str, Any] = Field(default_factory=dict)
    is_read: bool
    read_at: datetime | None = None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    next_cursor: str | None = None
    has_more: bool = False
    unread_count: int = 0


class UnreadCountResponse(BaseModel):
    unread_count: int


class NotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    pinned_announcements: bool
    replies_and_reactions: bool
    civic_and_event_reminders: bool
    email_enabled: bool
    push_enabled: bool


class NotificationPreferenceUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    pinned_announcements: bool | None = None
    replies_and_reactions: bool | None = None
    civic_and_event_reminders: bool | None = None
    email_enabled: bool | None = None
    push_enabled: bool | None = None
