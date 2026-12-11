"""FastAPI router for Notifications and Notification Preferences.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.schemas.notification import (
    NotificationFilter,
    NotificationItemOut,
    NotificationPreferencesOut,
    NotificationPreferencesUpdate,
    NotificationsPayloadOut,
)
from app.services.notifications import service as notifications_service
from app.services.p2_contracts import AuthenticatedUser, get_current_user, get_db

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=NotificationsPayloadOut)
def list_notifications(
    filter_by: NotificationFilter = Query(default="all", alias="filter"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationsPayloadOut:
    return notifications_service.list_notifications(
        db, current_user.id, filter_by=filter_by, limit=limit, offset=offset
    )


@router.post("/{notification_id}/read", response_model=NotificationItemOut)
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationItemOut:
    return notifications_service.mark_notification_read(db, current_user.id, notification_id)


@router.post("/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, int]:
    updated = notifications_service.mark_all_notifications_read(db, current_user.id)
    return {"updated_count": updated}


@router.get("/preferences", response_model=NotificationPreferencesOut)
def get_preferences(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationPreferencesOut:
    pref = notifications_service.get_or_create_preferences(db, current_user.id)
    return NotificationPreferencesOut.model_validate(pref)


@router.patch("/preferences", response_model=NotificationPreferencesOut)
def update_preferences(
    payload: NotificationPreferencesUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NotificationPreferencesOut:
    return notifications_service.update_preferences(db, current_user.id, payload)
