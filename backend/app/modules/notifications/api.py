"""FastAPI REST router for Notifications and Notification Preferences.

Owned by Person 2 (Communities & Engagement).
Export name: `router` (unregistered in central router until Person 1 lands routing).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.modules.notifications.schemas import (
    NotificationListResponse,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdateRequest,
    NotificationResponse,
    UnreadCountResponse,
)
from app.modules.notifications.service import NotificationService
from app.services.p2_contracts import (
    AuthenticatedUser,
    get_current_user,
    get_db,
    get_notification_dispatcher,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


def get_db_session() -> Any:
    # TODO(contract: db_session v1): Wire to Person 1 get_db dependency
    return get_db()


@router.get("", response_model=NotificationListResponse)
def list_notifications_endpoint(
    cursor: str | None = Query(default=None, description="ISO timestamp cursor for keyset pagination"),
    limit: int = Query(default=20, ge=1, le=50),
    unread_only: bool = Query(default=False),
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationListResponse:
    """Fetch keyset cursor-paginated notifications for the authenticated user.

    Strictly IDOR protected: returns only notifications destined for current_user.
    """
    service = NotificationService(db, dispatcher=get_notification_dispatcher())
    result = service.list_notifications(
        recipient_id=current_user.id,
        cursor=cursor,
        limit=limit,
        unread_only=unread_only,
    )
    items = [NotificationResponse.model_validate(n) for n in result["items"]]
    return NotificationListResponse(
        items=items,
        next_cursor=result["next_cursor"],
        has_more=result["has_more"],
        unread_count=result["unread_count"],
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
def get_unread_count_endpoint(
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UnreadCountResponse:
    """Get the current count of unread notifications for the caller."""
    service = NotificationService(db, dispatcher=get_notification_dispatcher())
    count = service.get_unread_count(current_user.id)
    return UnreadCountResponse(unread_count=count)


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read_endpoint(
    notification_id: str,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationResponse:
    """Mark a specific notification as read.

    Enforces IDOR guard: cannot mark another user's notification.
    """
    service = NotificationService(db, dispatcher=get_notification_dispatcher())
    notif = service.mark_as_read(notification_id=notification_id, recipient_id=current_user.id)
    if not notif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found or access denied.",
        )
    return NotificationResponse.model_validate(notif)


@router.post("/read-all", status_code=status.HTTP_200_OK)
def mark_all_read_endpoint(
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, Any]:
    """Mark all unread notifications for the caller as read."""
    service = NotificationService(db, dispatcher=get_notification_dispatcher())
    count = service.mark_all_as_read(recipient_id=current_user.id)
    return {"status": "success", "marked_read_count": count}


@router.get("/preferences", response_model=NotificationPreferenceResponse)
def get_preferences_endpoint(
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationPreferenceResponse:
    """Get the caller's notification channel and category preferences."""
    service = NotificationService(db, dispatcher=get_notification_dispatcher())
    pref = service.get_preferences(current_user.id)
    return NotificationPreferenceResponse.model_validate(pref)


@router.put("/preferences", response_model=NotificationPreferenceResponse)
def update_preferences_endpoint(
    payload: NotificationPreferenceUpdateRequest,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationPreferenceResponse:
    """Update notification category suppression preferences."""
    service = NotificationService(db, dispatcher=get_notification_dispatcher())
    updated = service.update_preferences(
        user_id=current_user.id,
        pinned_announcements=payload.pinned_announcements,
        replies_and_reactions=payload.replies_and_reactions,
        civic_and_event_reminders=payload.civic_and_event_reminders,
        email_enabled=payload.email_enabled,
        push_enabled=payload.push_enabled,
    )
    return NotificationPreferenceResponse.model_validate(updated)
