"""FastAPI router for Ward Events, RSVP, and Attendance.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.schemas.event import (
    EventAttendeeOut,
    EventCheckInRequest,
    EventRsvpStatus,
    EventRsvpUpdate,
    WardEventCreate,
    WardEventOut,
)
from app.services.events import service as events_service
from app.services.p2_contracts import (
    AuthenticatedUser,
    NotificationDispatcherProtocol,
    get_current_user,
    get_db,
    get_notification_dispatcher,
    get_optional_user,
)

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("", response_model=list[WardEventOut])
def list_events(
    category: str | None = Query(default=None),
    province: str | None = Query(default=None),
    community_id: str | None = Query(default=None),
    featured_only: bool = Query(default=False),
    q: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
) -> list[WardEventOut]:
    return events_service.list_events(
        db,
        viewer_id=viewer.id if viewer else None,
        category=category,
        province=province,
        community_id=community_id,
        featured_only=featured_only,
        query=q,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=WardEventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: WardEventCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
    dispatcher: NotificationDispatcherProtocol = Depends(get_notification_dispatcher),
) -> WardEventOut:
    return events_service.create_event(db, payload, current_user, dispatcher=dispatcher)


@router.get("/{event_id_or_slug}", response_model=WardEventOut)
def get_event(
    event_id_or_slug: str,
    db: Session = Depends(get_db),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
) -> WardEventOut:
    return events_service.get_event(
        db, event_id_or_slug, viewer_id=viewer.id if viewer else None
    )


@router.put("/{event_id_or_slug}/rsvp", response_model=WardEventOut)
def update_rsvp(
    event_id_or_slug: str,
    payload: EventRsvpUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
    dispatcher: NotificationDispatcherProtocol = Depends(get_notification_dispatcher),
) -> WardEventOut:
    return events_service.update_rsvp(
        db, event_id_or_slug, payload.status, current_user, dispatcher=dispatcher
    )


@router.get("/{event_id_or_slug}/attendees", response_model=list[EventAttendeeOut])
def list_attendees(
    event_id_or_slug: str,
    status_filter: EventRsvpStatus | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[EventAttendeeOut]:
    return events_service.list_attendees(db, event_id_or_slug, status_filter=status_filter)


@router.post("/{event_id_or_slug}/check-in", response_model=EventAttendeeOut)
def check_in_attendee(
    event_id_or_slug: str,
    payload: EventCheckInRequest | None = None,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> EventAttendeeOut:
    target_user_id = payload.user_id if payload else None
    return events_service.check_in_attendee(db, event_id_or_slug, target_user_id, current_user)
