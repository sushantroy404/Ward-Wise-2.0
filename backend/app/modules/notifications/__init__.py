"""Notifications module public exports."""

from backend.app.modules.notifications.models import (
    Notification,
    NotificationPreference,
    NotificationType,
)
from backend.app.modules.notifications.repository import NotificationRepository
from backend.app.modules.notifications.schemas import (
    MarkReadResponse,
    NotificationCreate,
    NotificationPreferenceSchema,
    NotificationPreferenceUpdate,
    NotificationResponse,
    UnreadCountResponse,
)
from backend.app.modules.notifications.service import (
    NotificationEventSubscriber,
    NotificationService,
)

__all__ = [
    "Notification",
    "NotificationPreference",
    "NotificationType",
    "NotificationRepository",
    "NotificationService",
    "NotificationEventSubscriber",
    "NotificationCreate",
    "NotificationResponse",
    "NotificationPreferenceSchema",
    "NotificationPreferenceUpdate",
    "UnreadCountResponse",
    "MarkReadResponse",
]
