"""Events and RSVPs API endpoints."""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user, get_current_user_optional
from backend.app.db.session import get_db
from backend.app.models.user import User
from backend.app.modules.events.schemas import (
    AttendeeItem,
    CheckInRequest,
    EventCreate,
    EventResponse,
    EventUpdate,
    RSVPCreate,
    RSVPResponse,
)
from backend.app.modules.events.service import EventService
from backend.app.schemas.common import ResponseEnvelope

router = APIRouter()


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    payload: EventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new event."""
    service = EventService(db)
    return await service.create_event(organizer=current_user, payload=payload)


@router.get("", response_model=List[EventResponse])
async def list_events(
    community_id: Optional[str] = None,
    ward_number: Optional[int] = None,
    category: Optional[str] = None,
    starts_after: Optional[datetime] = None,
    starts_before: Optional[datetime] = None,
    upcoming_only: bool = True,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """List events with visibility, category, ward, and date range filtering."""
    service = EventService(db)
    return await service.list_events(
        viewer=current_user,
        community_id=community_id,
        ward_number=ward_number,
        category=category,
        starts_after=starts_after,
        starts_before=starts_before,
        upcoming_only=upcoming_only,
        limit=limit,
        offset=offset,
    )


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Get single event details."""
    service = EventService(db)
    return await service.get_event(event_id=event_id, viewer=current_user)


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: str,
    payload: EventUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update event details (organizer or admin only)."""
    service = EventService(db)
    return await service.update_event(actor=current_user, event_id=event_id, payload=payload)


@router.delete("/{event_id}", response_model=EventResponse)
async def cancel_event(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cancel event (organizer or admin only)."""
    service = EventService(db)
    return await service.cancel_event(actor=current_user, event_id=event_id)


@router.post("/{event_id}/rsvps", response_model=RSVPResponse)
async def rsvp_event(
    event_id: str,
    payload: RSVPCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """RSVP to an event (supports waitlist if capacity exceeded)."""
    service = EventService(db)
    return await service.rsvp_event(
        user=current_user,
        event_id=event_id,
        payload=payload,
    )


@router.get("/{event_id}/attendees", response_model=List[AttendeeItem])
async def list_event_attendees(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """List attendees for an event (organizer sees all including waitlist; public sees GOING)."""
    service = EventService(db)
    return await service.list_attendees(event_id=event_id, viewer=current_user)


@router.get("/{event_id}/rsvps", response_model=List[RSVPResponse])
async def list_event_rsvps(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """List RSVPs for an event."""
    service = EventService(db)
    return await service.list_rsvps(event_id=event_id, viewer=current_user)


@router.post("/{event_id}/check-in", response_model=RSVPResponse)
async def check_in_attendee(
    event_id: str,
    payload: CheckInRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Check in an attendee at an event (organizer or staff only)."""
    service = EventService(db)
    return await service.check_in_attendee(
        actor=current_user,
        event_id=event_id,
        target_user_id=payload.target_user_id,
    )
