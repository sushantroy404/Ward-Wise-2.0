"""Pydantic schemas for Notifications, Triggers, and Notification Preferences."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


NotificationCategory = Literal[
    "comment", "announcement", "reaction", "follow", "event", "grievance"
]
NotificationFilter = Literal["all", "unread", "communities", "civic-events"]
NotificationGroup = Literal["new", "earlier"]


class NotificationItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    group: NotificationGroup
    category: NotificationCategory
    actor_name: str | None = None
    actor_avatar_url: str | None = None
    message_prefix: str | None = None
    actor_label: str | None = None
    message_middle: str
    context_label: str | None = None
    message_suffix: str | None = None
    target_to: str
    is_read: bool
    created_at: datetime


class NotificationPreferencesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pinned_announcements: bool
    replies_and_reactions: bool
    civic_and_event_reminders: bool


class NotificationPreferencesUpdate(BaseModel):
    pinned_announcements: bool | None = None
    replies_and_reactions: bool | None = None
    civic_and_event_reminders: bool | None = None


class NotificationsPayloadOut(BaseModel):
    items: list[NotificationItemOut]
    unread_count: int
    preferences: NotificationPreferencesOut


class NotificationTriggerCreate(BaseModel):
    """Internal/service-level trigger payload for emitting a notification."""

    recipient_user_id: str = Field(min_length=1, max_length=64)
    category: NotificationCategory
    actor_user_id: str | None = None
    actor_name: str | None = None
    actor_avatar_url: str | None = None
    message_prefix: str | None = None
    actor_label: str | None = None
    message_middle: str = Field(min_length=1, max_length=500)
    context_label: str | None = None
    message_suffix: str | None = None
    target_to: str = "/notifications"
