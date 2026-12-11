"""Database repository for Events, RSVPs, Waitlist, and Attendance.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.events.models import Event, EventRSVP


class EventRepository:
    """Encapsulates all persistence operations for the Event domain."""

    def __init__(self, session: Session) -> None:
        self.session = session

    # -------------------------------------------------------------------------
    # Event Queries and Mutations
    # -------------------------------------------------------------------------

    def create(self, event: Event) -> Event:
        self.session.add(event)
        self.session.flush()
        return event

    def get_by_id(self, event_id: str) -> Event | None:
        return self.session.get(Event, event_id)

    def get_by_slug(self, slug: str) -> Event | None:
        stmt = select(Event).where(Event.slug == slug)
        return self.session.scalar(stmt)

    def update(self, event: Event) -> Event:
        event.updated_at = datetime.now(timezone.utc)
        self.session.add(event)
        self.session.flush()
        return event

    def list_upcoming(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        province: str | None = None,
        category: str | None = None,
        community_id: str | None = None,
        include_cancelled: bool = False,
    ) -> Sequence[Event]:
        stmt = select(Event)
        if not include_cancelled:
            stmt = stmt.where(Event.status != "cancelled")

        if province:
            stmt = stmt.where(Event.province == province)
        if category and category != "all":
            stmt = stmt.where(Event.category == category)
        if community_id:
            stmt = stmt.where(Event.community_id == community_id)

        stmt = stmt.order_by(Event.starts_at.asc(), Event.created_at.desc()).offset(offset).limit(limit)
        return self.session.scalars(stmt).all()

    def list_filtered(
        self,
        *,
        upcoming_only: bool = True,
        starts_after: datetime | None = None,
        starts_before: datetime | None = None,
        ward_label: str | None = None,
        province: str | None = None,
        category: str | None = None,
        community_id: str | None = None,
        status: str | None = None,
        visibility: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Sequence[Event]:
        stmt = select(Event)
        now = datetime.now(timezone.utc)

        if status:
            stmt = stmt.where(Event.status == status)
        elif upcoming_only:
            stmt = stmt.where(Event.status != "cancelled", Event.ends_at >= now)

        if starts_after:
            stmt = stmt.where(Event.starts_at >= starts_after)
        if starts_before:
            stmt = stmt.where(Event.starts_at <= starts_before)
        if province and province != "all":
            stmt = stmt.where(Event.province == province)
        if category and category != "all":
            stmt = stmt.where(Event.category == category)
        if community_id:
            stmt = stmt.where(Event.community_id == community_id)
        if visibility:
            stmt = stmt.where(Event.visibility == visibility)
        if ward_label:
            stmt = stmt.where(
                (Event.location_label.ilike(f"%{ward_label}%"))
                | (Event.venue.ilike(f"%{ward_label}%"))
                | (Event.location.ilike(f"%{ward_label}%"))
            )

        stmt = stmt.order_by(Event.starts_at.asc(), Event.created_at.desc()).offset(offset).limit(limit)
        return self.session.scalars(stmt).all()

    def count_filtered(
        self,
        *,
        upcoming_only: bool = True,
        starts_after: datetime | None = None,
        starts_before: datetime | None = None,
        ward_label: str | None = None,
        province: str | None = None,
        category: str | None = None,
        community_id: str | None = None,
        status: str | None = None,
        visibility: str | None = None,
    ) -> int:
        stmt = select(func.count()).select_from(Event)
        now = datetime.now(timezone.utc)

        if status:
            stmt = stmt.where(Event.status == status)
        elif upcoming_only:
            stmt = stmt.where(Event.status != "cancelled", Event.ends_at >= now)

        if starts_after:
            stmt = stmt.where(Event.starts_at >= starts_after)
        if starts_before:
            stmt = stmt.where(Event.starts_at <= starts_before)
        if province and province != "all":
            stmt = stmt.where(Event.province == province)
        if category and category != "all":
            stmt = stmt.where(Event.category == category)
        if community_id:
            stmt = stmt.where(Event.community_id == community_id)
        if visibility:
            stmt = stmt.where(Event.visibility == visibility)
        if ward_label:
            stmt = stmt.where(
                (Event.location_label.ilike(f"%{ward_label}%"))
                | (Event.venue.ilike(f"%{ward_label}%"))
                | (Event.location.ilike(f"%{ward_label}%"))
            )

        return self.session.scalar(stmt) or 0

    def list_near_ward(
        self,
        ward_label: str,
        province: str | None = None,
        limit: int = 10,
    ) -> Sequence[Event]:
        stmt = select(Event).where(Event.status != "cancelled")
        if province:
            stmt = stmt.where(Event.province == province)
        if ward_label:
            stmt = stmt.where(
                (Event.location_label.ilike(f"%{ward_label}%"))
                | (Event.venue.ilike(f"%{ward_label}%"))
                | (Event.location.ilike(f"%{ward_label}%"))
            )
        stmt = stmt.order_by(Event.starts_at.asc()).limit(limit)
        return self.session.scalars(stmt).all()

    def list_by_community(
        self,
        community_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> Sequence[Event]:
        stmt = (
            select(Event)
            .where(Event.community_id == community_id, Event.status != "cancelled")
            .order_by(Event.starts_at.asc())
            .offset(offset)
            .limit(limit)
        )
        return self.session.scalars(stmt).all()

    # -------------------------------------------------------------------------
    # RSVP and Waitlist Queries and Mutations
    # -------------------------------------------------------------------------

    def get_rsvp(self, event_id: str, user_id: str) -> EventRSVP | None:
        stmt = select(EventRSVP).where(
            EventRSVP.event_id == event_id,
            EventRSVP.user_id == user_id,
        )
        return self.session.scalar(stmt)

    def create_rsvp(self, rsvp: EventRSVP) -> EventRSVP:
        self.session.add(rsvp)
        self.session.flush()
        return rsvp

    def update_rsvp(self, rsvp: EventRSVP) -> EventRSVP:
        rsvp.updated_at = datetime.now(timezone.utc)
        self.session.add(rsvp)
        self.session.flush()
        return rsvp

    def list_rsvps_for_event(
        self,
        event_id: str,
        status: str | None = None,
    ) -> Sequence[EventRSVP]:
        stmt = select(EventRSVP).where(EventRSVP.event_id == event_id)
        if status:
            stmt = stmt.where(EventRSVP.status == status)
        stmt = stmt.order_by(EventRSVP.created_at.asc())
        return self.session.scalars(stmt).all()

    def get_next_waitlisted(self, event_id: str) -> EventRSVP | None:
        stmt = (
            select(EventRSVP)
            .where(
                EventRSVP.event_id == event_id,
                EventRSVP.status == "waitlist",
            )
            .order_by(EventRSVP.waitlist_position.asc().nullslast(), EventRSVP.created_at.asc())
            .limit(1)
        )
        return self.session.scalar(stmt)

    def get_max_waitlist_position(self, event_id: str) -> int:
        stmt = select(func.max(EventRSVP.waitlist_position)).where(
            EventRSVP.event_id == event_id,
            EventRSVP.status == "waitlist",
        )
        max_pos = self.session.scalar(stmt)
        return max_pos or 0

    def count_rsvps(self, event_id: str, status: str) -> int:
        stmt = (
            select(func.count())
            .select_from(EventRSVP)
            .where(EventRSVP.event_id == event_id, EventRSVP.status == status)
        )
        return self.session.scalar(stmt) or 0

    def recompute_and_save_counts(self, event: Event) -> Event:
        event.going_count = self.count_rsvps(event.id, "going")
        event.interested_count = self.count_rsvps(event.id, "interested")
        event.waitlist_count = self.count_rsvps(event.id, "waitlist")
        self.session.add(event)
        self.session.flush()
        return event
