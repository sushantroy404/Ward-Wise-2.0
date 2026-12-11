"""FastAPI REST router for Civic & Community Events, RSVPs, and Attendance.

Owned by Person 2 (Communities & Engagement).
Export name: `router` (unregistered in central router until Person 1 lands routing).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.modules.events.models import Event, EventRSVP
from app.modules.events.schemas import (
    AttendeeResponse,
    CheckInRequest,
    EventCancelRequest,
    EventCreateRequest,
    EventListResponse,
    EventResponse,
    EventRSVPRequest,
    EventRSVPResponse,
    EventUpdateRequest,
)
from app.modules.events.service import EventService
from app.modules.notifications.event_bus import DomainEventBus, InMemoryDomainEventBus
from app.services.p2_contracts import (
    AuthenticatedUser,
    PostServiceProtocol,
    get_current_user,
    get_db,
    get_optional_user,
    get_post_service,
)

router = APIRouter(prefix="/events", tags=["events"])

_default_event_bus = InMemoryDomainEventBus()


def get_event_bus() -> DomainEventBus:
    return _default_event_bus


def get_db_session() -> Any:
    # TODO(contract: db_session v1): Wire to Person 1 get_db dependency
    return get_db()


def _to_event_response(
    event: Event,
    user_rsvp: EventRSVP | None = None,
) -> EventResponse:
    return EventResponse(
        id=event.id,
        slug=event.slug,
        title=event.title,
        description=event.description,
        cover_image_url=event.cover_image_url or "",
        category=event.category,
        starts_at=event.starts_at,
        ends_at=event.ends_at,
        date_iso=event.date_iso,
        start_time=event.start_time,
        end_time=event.end_time,
        location=event.location,
        venue=event.venue,
        location_label=event.location_label,
        province=event.province,
        online_link=event.online_link,
        organizer_user_id=event.organizer_user_id,
        organizer_name=event.organizer_name,
        organizer_role=event.organizer_role,
        community_id=event.community_id,
        visibility=event.visibility,
        status=event.status,
        capacity=event.capacity,
        waitlist_enabled=event.waitlist_enabled,
        going_count=event.going_count,
        interested_count=event.interested_count,
        waitlist_count=event.waitlist_count,
        is_featured=event.is_featured,
        user_rsvp_status=user_rsvp.status if user_rsvp else None,
        user_waitlist_position=user_rsvp.waitlist_position if user_rsvp else None,
        created_at=event.created_at,
        updated_at=event.updated_at,
    )


@router.get("", response_model=EventListResponse)
def list_events_endpoint(
    upcoming: bool = Query(default=True, description="Filter for upcoming events only"),
    ward_label: str | None = Query(default=None, description="Filter by ward name/label"),
    community_id: str | None = Query(default=None, description="Filter by community ID"),
    category: str | None = Query(default=None, description="Filter by event category"),
    province: str | None = Query(default=None, description="Filter by province"),
    starts_after: datetime | None = Query(default=None, description="Events starting after timestamp"),
    starts_before: datetime | None = Query(default=None, description="Events starting before timestamp"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db_session),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> EventListResponse:
    """Discover upcoming civic and community events with flexible filtering."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    events, total = service.list_events(
        upcoming_only=upcoming,
        starts_after=starts_after,
        starts_before=starts_before,
        ward_label=ward_label,
        province=province,
        category=category,
        community_id=community_id,
        limit=limit,
        offset=offset,
        viewer=viewer,
    )
    items = []
    for e in events:
        user_rsvp = None
        if viewer:
            user_rsvp = service.repo.get_rsvp(e.id, viewer.id)
        items.append(_to_event_response(e, user_rsvp))

    return EventListResponse(items=items, total=total)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event_endpoint(
    payload: EventCreateRequest,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> EventResponse:
    """Create a new civic or community event."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        created = service.create_event(
            organizer=current_user,
            title=payload.title,
            description=payload.description,
            starts_at=payload.starts_at,
            ends_at=payload.ends_at,
            location=payload.location,
            venue=payload.venue,
            location_label=payload.location_label,
            province=payload.province,
            online_link=payload.online_link,
            capacity=payload.capacity,
            waitlist_enabled=payload.waitlist_enabled,
            visibility=payload.visibility,
            status=payload.status,
            community_id=payload.community_id,
            category=payload.category,
            cover_image_url=payload.cover_image_url,
            announce_in_feed=payload.announce_in_feed,
        )
        return _to_event_response(created)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.get("/{event_id_or_slug}", response_model=EventResponse)
def get_event_endpoint(
    event_id_or_slug: str,
    db: Session = Depends(get_db_session),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> EventResponse:
    """Get event details by ID or slug."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        event = service.get_event_by_id_or_slug(event_id_or_slug, viewer=viewer)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

    user_rsvp = None
    if viewer:
        user_rsvp = service.repo.get_rsvp(event.id, viewer.id)
    return _to_event_response(event, user_rsvp)


@router.patch("/{event_id}", response_model=EventResponse)
def update_event_endpoint(
    event_id: str,
    payload: EventUpdateRequest,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> EventResponse:
    """Update event properties. Authorized for organizer or administrator only."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    updates = payload.model_dump(exclude_unset=True)
    try:
        updated = service.update_event(event_id, current_user, **updates)
        user_rsvp = service.repo.get_rsvp(updated.id, current_user.id)
        return _to_event_response(updated, user_rsvp)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.post("/{event_id}/cancel", response_model=EventResponse)
def cancel_event_endpoint(
    event_id: str,
    payload: EventCancelRequest,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> EventResponse:
    """Cancel an event and notify attendees."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        cancelled = service.cancel_event(event_id, current_user, reason=payload.reason)
        return _to_event_response(cancelled)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{event_id}/rsvp", response_model=EventRSVPResponse)
def rsvp_event_endpoint(
    event_id: str,
    payload: EventRSVPRequest,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> EventRSVPResponse:
    """RSVP to an event with capacity enforcement and automatic waitlist promotion."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        user_rsvp, _ = service.rsvp_event(event_id, current_user, payload.status)
        return EventRSVPResponse.model_validate(user_rsvp)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{event_id}/attendees", response_model=list[AttendeeResponse])
def list_attendees_endpoint(
    event_id: str,
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db_session),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> list[AttendeeResponse]:
    """List event attendees (organizers see all RSVP statuses and check-ins; public sees going/interested)."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        attendees = service.list_attendees(event_id, viewer=viewer, status=status_filter)
        return [AttendeeResponse.model_validate(a) for a in attendees]
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{event_id}/check-in", response_model=EventRSVPResponse)
def check_in_attendee_endpoint(
    event_id: str,
    payload: CheckInRequest,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> EventRSVPResponse:
    """Check in an attendee at the event venue. Restricted to organizer or administrator."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        updated = service.check_in_attendance(event_id, payload.user_id, current_user)
        return EventRSVPResponse.model_validate(updated)
    except KeyError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{event_id}/announce-feed", status_code=status.HTTP_200_OK)
def announce_feed_endpoint(
    event_id: str,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> dict[str, Any]:
    """Publish an announcement post for this event into its community feed."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        post = service.announce_in_feed(event_id, current_user)
        return {"status": "announced", "post_id": getattr(post, "id", None)}
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{event_id}/reminder", status_code=status.HTTP_200_OK)
def trigger_reminder_endpoint(
    event_id: str,
    db: Session = Depends(get_db_session),
    current_user: AuthenticatedUser = Depends(get_current_user),
    event_bus: DomainEventBus = Depends(get_event_bus),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> dict[str, Any]:
    """Trigger reminder notifications for confirmed event attendees."""
    service = EventService(db, post_service=post_service, event_bus=event_bus)
    try:
        count = service.send_reminder(event_id, current_user)
        return {"status": "reminded", "recipient_count": count}
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
