"""Event domain service implementing business logic, RSVP capacity, waitlist promotion, and feed announcement."""

from datetime import datetime, timezone
from typing import Any, List, Optional, Sequence
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.events import event_bus
from backend.app.core.exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
)
from backend.app.modules.events.models import Event, EventRSVP, EventStatus, EventVisibility, RSVPStatus
from backend.app.modules.events.repository import EventRepository
from backend.app.modules.events.schemas import (
    AttendeeItem,
    EventCreate,
    EventResponse,
    EventUpdate,
    RSVPCreate,
    RSVPResponse,
)


class EventService:
    """Core domain service for Events, RSVPs, and Check-ins."""

    def __init__(
        self,
        db: AsyncSession,
        repo: Optional[EventRepository] = None,
        post_service: Optional[Any] = None,
    ) -> None:
        self.db = db
        self.repo = repo or EventRepository(db)
        self.post_service = post_service

    def _check_is_staff_or_admin(self, user: Any) -> bool:
        role = getattr(user, "role", None)
        role_value = getattr(role, "value", str(role)).lower() if role else ""
        return role_value in {"admin", "superadmin", "moderator"}

    async def _require_event(self, event_id: str, load_rsvps: bool = False) -> Event:
        event = await self.repo.get_by_id(event_id, load_rsvps=load_rsvps)
        if not event:
            raise NotFoundException(f"Event with id '{event_id}' not found", code="EVENT_NOT_FOUND")
        return event

    # -------------------------------------------------------------------------
    # Event Lifecycle
    # -------------------------------------------------------------------------

    async def create_event(self, organizer: Any, payload: EventCreate) -> EventResponse:
        """Create a new event. If announced in a community, creates a canonical post."""
        organizer_id = str(getattr(organizer, "id", ""))
        if not organizer_id:
            raise ForbiddenException("Authentication required to create an event")

        if payload.ends_at <= payload.starts_at:
            raise BadRequestException("Event end time must be after start time")

        event = Event(
            community_id=payload.community_id,
            organizer_id=organizer_id,
            title=payload.title,
            description=payload.description,
            starts_at=payload.starts_at,
            ends_at=payload.ends_at,
            location=payload.location,
            ward_number=payload.ward_number,
            municipality=payload.municipality,
            online_link=payload.online_link,
            cover_image_url=payload.cover_image_url,
            category=payload.category,
            capacity=payload.capacity,
            visibility=payload.visibility,
            status=payload.status,
            going_count=0,
            interested_count=0,
            waitlist_count=0,
        )
        event = await self.repo.create_event(event)

        # Community-feed integration: announce event via canonical post if post_service supplied
        if payload.announce_to_community and self.post_service:
            try:
                # Use User object or author compatibility
                author_obj = organizer
                if not hasattr(author_obj, "username"):
                    from backend.app.models.user import User, UserRole
                    author_obj = User(
                        id=organizer_id,
                        full_name=getattr(organizer, "full_name", "Organizer"),
                        username=getattr(organizer, "username", "organizer"),
                        role=UserRole.CITIZEN,
                    )
                post = await self.post_service.create_post(
                    source_type="event",
                    source_id=event.id,
                    author=author_obj,
                    payload={
                        "body": f"📅 New Event: {event.title}\n\n{event.description}\n\n📍 Location: {event.location}\n⏰ Starts: {event.starts_at.isoformat()}",
                    },
                )
                if post and hasattr(post, "id"):
                    event.post_id = str(post.id)
                    await self.repo.update_event(event)
            except Exception as e:
                logger.error(f"Failed to announce event on feed: {e}", exc_info=True)

        # Emit domain event
        await event_bus.emit(
            "event.created",
            {
                "event_id": event.id,
                "title": event.title,
                "organizer_id": organizer_id,
                "community_id": event.community_id,
                "starts_at": event.starts_at.isoformat(),
            },
        )

        return EventResponse.model_validate(event)

    async def update_event(self, actor: Any, event_id: str, payload: EventUpdate) -> EventResponse:
        """Update event details. Only organizer or staff can update."""
        event = await self._require_event(event_id)
        actor_id = str(getattr(actor, "id", ""))

        if not self._check_is_staff_or_admin(actor) and event.organizer_id != actor_id:
            raise ForbiddenException("Only the event organizer or an admin can update this event")

        data = payload.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(event, key, value)

        if event.ends_at <= event.starts_at:
            raise BadRequestException("Event end time must be after start time")

        event = await self.repo.update_event(event)

        # Emit domain event for update
        await event_bus.emit(
            "event.updated",
            {
                "event_id": event.id,
                "title": event.title,
                "organizer_id": event.organizer_id,
                "community_id": event.community_id,
                "starts_at": event.starts_at.isoformat(),
            },
        )
        return EventResponse.model_validate(event)

    async def cancel_event(self, actor: Any, event_id: str, reason: Optional[str] = None) -> EventResponse:
        """Cancel an event. Emits event.cancelled notification."""
        event = await self._require_event(event_id)
        actor_id = str(getattr(actor, "id", ""))

        if not self._check_is_staff_or_admin(actor) and event.organizer_id != actor_id:
            raise ForbiddenException("Only the event organizer or an admin can cancel this event")

        event.status = EventStatus.CANCELLED
        await self.repo.update_event(event)

        # Notify RSVPs via event bus
        await event_bus.emit(
            "event.cancelled",
            {
                "event_id": event.id,
                "title": event.title,
                "organizer_id": event.organizer_id,
                "community_id": event.community_id,
                "reason": reason or "The event was cancelled by the organizer.",
            },
        )

        return EventResponse.model_validate(event)

    async def get_event(self, event_id: str, viewer: Optional[Any] = None) -> EventResponse:
        """Fetch single event details with viewer RSVP status."""
        event = await self._require_event(event_id)

        user_status = None
        user_checked_in = None
        if viewer:
            viewer_id = str(getattr(viewer, "id", ""))
            rsvp = await self.repo.get_rsvp(event.id, viewer_id)
            if rsvp:
                user_status = rsvp.status
                user_checked_in = rsvp.checked_in

        res = EventResponse.model_validate(event)
        res.user_rsvp_status = user_status
        res.user_checked_in = user_checked_in
        return res

    async def list_events(
        self,
        viewer: Optional[Any] = None,
        community_id: Optional[str] = None,
        ward_number: Optional[int] = None,
        category: Optional[str] = None,
        starts_after: Optional[datetime] = None,
        starts_before: Optional[datetime] = None,
        upcoming_only: bool = True,
        limit: int = 20,
        offset: int = 0,
    ) -> List[EventResponse]:
        """List events with optional upcoming, ward, category, date range, or community filters."""
        events = await self.repo.list_events(
            community_id=community_id,
            ward_number=ward_number,
            category=category,
            starts_after=starts_after,
            starts_before=starts_before,
            upcoming_only=upcoming_only,
            limit=limit,
            offset=offset,
        )

        rsvp_map = {}
        if viewer and events:
            viewer_id = str(getattr(viewer, "id", ""))
            user_rsvps = await self.repo.list_user_rsvps(viewer_id, [e.id for e in events])
            rsvp_map = {r.event_id: r for r in user_rsvps}

        results = []
        for e in events:
            item = EventResponse.model_validate(e)
            if e.id in rsvp_map:
                item.user_rsvp_status = rsvp_map[e.id].status
                item.user_checked_in = rsvp_map[e.id].checked_in
            results.append(item)

        return results

    # -------------------------------------------------------------------------
    # RSVP and Capacity / Waitlist Promotion
    # -------------------------------------------------------------------------

    async def rsvp_event(self, user: Any, event_id: str, payload: RSVPCreate) -> RSVPResponse:
        """RSVP to an event.

        - If requested status is GOING:
          - If capacity is defined and current going_count >= capacity, automatically places user in WAITLIST.
        - If previously GOING and changes to NOT_GOING or INTERESTED:
          - Decrements going_count and auto-promotes earliest waitlisted user to GOING.
        """
        event = await self._require_event(event_id)
        if event.status == EventStatus.CANCELLED:
            raise BadRequestException("Cannot RSVP to a cancelled event")

        user_id = str(getattr(user, "id", ""))
        if not user_id:
            raise ForbiddenException("Authentication required to RSVP")

        desired_status = payload.status
        actual_status = desired_status

        # Check capacity if desiring to go
        if desired_status == RSVPStatus.GOING and event.capacity is not None:
            current_going = await self.repo.count_rsvps_by_status(event.id, RSVPStatus.GOING)
            existing = await self.repo.get_rsvp(event.id, user_id)
            is_already_going = existing and existing.status == RSVPStatus.GOING

            if not is_already_going and current_going >= event.capacity:
                actual_status = RSVPStatus.WAITLIST

        rsvp = await self.repo.get_rsvp(event.id, user_id)
        previous_status = rsvp.status if rsvp else None

        if rsvp:
            rsvp.status = actual_status
        else:
            rsvp = EventRSVP(
                event_id=event.id,
                user_id=user_id,
                status=actual_status,
                checked_in=False,
            )
            await self.repo.create_rsvp(rsvp)

        await self.db.flush()

        # If user was GOING and changed to NOT_GOING/INTERESTED, promote from waitlist
        if previous_status == RSVPStatus.GOING and actual_status != RSVPStatus.GOING:
            await self._promote_waitlist_if_available(event)

        # Refresh counts on event
        await self.repo.sync_event_counts(event.id)

        # Emit domain event for notification
        await event_bus.emit(
            "event.rsvp",
            {
                "event_id": event.id,
                "user_id": user_id,
                "status": actual_status.value,
                "event_title": event.title,
                "organizer_id": event.organizer_id,
            },
        )

        return RSVPResponse.model_validate(rsvp)

    async def _promote_waitlist_if_available(self, event: Event) -> Optional[EventRSVP]:
        """Promote the earliest waitlisted RSVP if capacity is available."""
        if event.capacity is None:
            return None

        current_going = await self.repo.count_rsvps_by_status(event.id, RSVPStatus.GOING)
        if current_going < event.capacity:
            candidate = await self.repo.get_earliest_waitlisted_rsvp(event.id)
            if candidate:
                candidate.status = RSVPStatus.GOING
                await self.db.flush()

                # Emit waitlist promotion notification event
                await event_bus.emit(
                    "event.waitlist_promoted",
                    {
                        "event_id": event.id,
                        "user_id": candidate.user_id,
                        "event_title": event.title,
                    },
                )
                return candidate
        return None

    async def list_attendees(
        self,
        event_id: str,
        viewer: Optional[Any] = None,
    ) -> List[AttendeeItem]:
        """List attendees for an event.
        
        Visibility:
        - Organizer and staff can see all attendees including WAITLIST and check-in times.
        - Non-organizers can only see attendees with status GOING.
        """
        event = await self._require_event(event_id)
        viewer_id = str(getattr(viewer, "id", "")) if viewer else None
        is_organizer = (viewer_id and event.organizer_id == viewer_id) or (viewer and self._check_is_staff_or_admin(viewer))

        filter_status = None if is_organizer else RSVPStatus.GOING
        rsvps = await self.repo.list_rsvps_by_event(event_id=event_id, status=filter_status)

        # Batch load users
        user_ids = [r.user_id for r in rsvps]
        users_map = {}
        if user_ids:
            from backend.app.models.user import User
            from sqlalchemy import select
            stmt = select(User).where(User.id.in_(user_ids))
            res = await self.db.execute(stmt)
            users_map = {u.id: u for u in res.scalars().all()}

        results = []
        for r in rsvps:
            u = users_map.get(r.user_id)
            results.append(
                AttendeeItem(
                    user_id=r.user_id,
                    username=u.username if u else None,
                    full_name=u.full_name if u else None,
                    avatar_url=u.avatar_url if u else None,
                    status=r.status,
                    checked_in=r.checked_in if is_organizer else False,
                    checked_in_at=r.checked_in_at if is_organizer else None,
                    created_at=r.created_at,
                )
            )
        return results

    async def list_rsvps(self, event_id: str, viewer: Optional[Any] = None) -> List[RSVPResponse]:
        """List raw RSVP records for an event."""
        rsvps = await self.repo.list_rsvps_by_event(event_id=event_id)
        return [RSVPResponse.model_validate(r) for r in rsvps]

    async def check_in_attendee(self, actor: Any, event_id: str, target_user_id: str) -> RSVPResponse:
        """Check in an attendee at the event venue. Only organizer or staff can check in."""
        event = await self._require_event(event_id)
        actor_id = str(getattr(actor, "id", ""))

        if not self._check_is_staff_or_admin(actor) and event.organizer_id != actor_id:
            raise ForbiddenException("Only event organizer or staff can check in attendees")

        rsvp = await self.repo.get_rsvp(event_id, target_user_id)
        if not rsvp:
            raise NotFoundException("No RSVP record found for target attendee")

        if rsvp.status not in {RSVPStatus.GOING, RSVPStatus.WAITLIST}:
            raise BadRequestException("User has not RSVPed as GOING to this event")

        rsvp.checked_in = True
        rsvp.checked_in_at = datetime.now(timezone.utc)
        rsvp.checked_in_by_id = actor_id
        await self.db.flush()

        return RSVPResponse.model_validate(rsvp)
