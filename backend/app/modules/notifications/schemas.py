"""Pydantic schemas for the Notifications domain."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.notifications.models import NotificationType


class NotificationCreate(BaseModel):
    recipient_id: str
    type: NotificationType
    actor_id: Optional[str] = None
    target_type: str
    target_id: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    group_key: Optional[str] = None


class NotificationResponse(BaseModel):
    id: str
    recipient_id: str
    type: NotificationType
    actor_id: Optional[str] = None
    target_type: str
    target_id: str
    payload: Dict[str, Any]
    read_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationPreferenceSchema(BaseModel):
    user_id: str
    email_enabled: bool = True
    push_enabled: bool = True
    event_reminders: bool = True
    community_updates: bool = True
    government_notices: bool = True

    model_config = ConfigDict(from_attributes=True)


class NotificationPreferenceUpdate(BaseModel):
    email_enabled: Optional[bool] = None
    push_enabled: Optional[bool] = None
    event_reminders: Optional[bool] = None
    community_updates: Optional[bool] = None
    government_notices: Optional[bool] = None


class UnreadCountResponse(BaseModel):
    unread_count: int


class MarkReadResponse(BaseModel):
    marked_count: int
