"""Database repository for Events and RSVPs."""

from datetime import datetime, timezone
from typing import List, Optional, Sequence
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.app.modules.events.models import Event, EventRSVP, EventStatus, EventVisibility, RSVPStatus


class EventRepository:
    """Repository handling CRUD and queries for Event and EventRSVP entities."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, event_id: str, load_rsvps: bool = False) -> Optional[Event]:
        """Fetch event by ID."""
        stmt = select(Event).where(Event.id == event_id)
        if load_rsvps:
            stmt = stmt.options(selectinload(Event.rsvps))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_event(self, event: Event) -> Event:
        """Create and flush new event."""
        self.db.add(event)
        await self.db.flush()
        return event

    async def update_event(self, event: Event) -> Event:
        """Update and flush event."""
        await self.db.flush()
        return event

    async def list_events(
        self,
        community_id: Optional[str] = None,
        ward_number: Optional[int] = None,
        category: Optional[str] = None,
        starts_after: Optional[datetime] = None,
        starts_before: Optional[datetime] = None,
        upcoming_only: bool = True,
        status: Optional[EventStatus] = EventStatus.PUBLISHED,
        limit: int = 20,
        offset: int = 0,
    ) -> Sequence[Event]:
        """List events with optional upcoming, ward, category, date range, or community filters."""
        stmt = select(Event)
        if status:
            stmt = stmt.where(Event.status == status)
        if community_id:
            stmt = stmt.where(Event.community_id == community_id)
        if ward_number is not None:
            stmt = stmt.where(Event.ward_number == ward_number)
        if category:
            stmt = stmt.where(Event.category == category)
        if starts_after:
            stmt = stmt.where(Event.starts_at >= starts_after)
        if starts_before:
            stmt = stmt.where(Event.starts_at <= starts_before)
        if upcoming_only:
            now = datetime.now(timezone.utc)
            stmt = stmt.where(Event.ends_at >= now)

        stmt = stmt.order_by(Event.starts_at.asc()).limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    # --- RSVP methods ---

    async def get_rsvp(self, event_id: str, user_id: str) -> Optional[EventRSVP]:
        """Fetch RSVP by event and user."""
        stmt = select(EventRSVP).where(
            EventRSVP.event_id == event_id,
            EventRSVP.user_id == user_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_rsvp(self, rsvp: EventRSVP) -> EventRSVP:
        """Create and flush new RSVP."""
        self.db.add(rsvp)
        await self.db.flush()
        return rsvp

    async def count_rsvps_by_status(self, event_id: str, status: RSVPStatus) -> int:
        """Count RSVPs for a given status."""
        stmt = select(func.count(EventRSVP.id)).where(
            EventRSVP.event_id == event_id,
            EventRSVP.status == status,
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def get_earliest_waitlisted_rsvp(self, event_id: str) -> Optional[EventRSVP]:
        """Get earliest waitlisted RSVP to promote when capacity frees up."""
        stmt = (
            select(EventRSVP)
            .where(
                EventRSVP.event_id == event_id,
                EventRSVP.status == RSVPStatus.WAITLIST,
            )
            .order_by(EventRSVP.created_at.asc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def sync_event_counts(self, event_id: str) -> None:
        """Recalculate and update denormalized counts on the event."""
        going_count = await self.count_rsvps_by_status(event_id, RSVPStatus.GOING)
        interested_count = await self.count_rsvps_by_status(event_id, RSVPStatus.INTERESTED)
        waitlist_count = await self.count_rsvps_by_status(event_id, RSVPStatus.WAITLIST)

        await self.db.execute(
            update(Event)
            .where(Event.id == event_id)
            .values(
                going_count=going_count,
                interested_count=interested_count,
                waitlist_count=waitlist_count,
            )
        )
        await self.db.flush()

    async def list_rsvps_by_event(
        self,
        event_id: str,
        status: Optional[RSVPStatus] = None,
    ) -> Sequence[EventRSVP]:
        """List RSVPs for an event."""
        stmt = select(EventRSVP).where(EventRSVP.event_id == event_id)
        if status:
            stmt = stmt.where(EventRSVP.status == status)
        stmt = stmt.order_by(EventRSVP.created_at.asc())
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def list_user_rsvps(self, user_id: str, event_ids: Sequence[str]) -> Sequence[EventRSVP]:
        """Batch lookup RSVPs for a user across a set of events."""
        if not event_ids:
            return []
        stmt = select(EventRSVP).where(
            EventRSVP.user_id == user_id,
            EventRSVP.event_id.in_(event_ids),
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()
