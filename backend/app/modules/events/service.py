"""Business logic for Civic and Community Events, RSVPs, Waitlist, and Attendance.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.events.models import Event, EventRSVP
from app.modules.events.repository import EventRepository
from app.services.p2_contracts import (
    AuthenticatedUser,
    PostServiceProtocol,
    get_post_service,
)


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text.lower())
    slug = re.sub(r"[-\s]+", "-", cleaned).strip("-")
    return f"{slug[:100]}-{uuid4().hex[:6]}"


class EventService:
    """Implements event creation, management, capacity-checked RSVP, and attendance."""

    def __init__(
        self,
        session: Session,
        post_service: PostServiceProtocol | None = None,
        event_bus: object | None = None,
    ) -> None:
        self.session = session
        self.repo = EventRepository(session)
        self.post_service = post_service or get_post_service()
        self.event_bus = event_bus

    # -------------------------------------------------------------------------
    # Event Management
    # -------------------------------------------------------------------------

    def create_event(
        self,
        *,
        organizer: AuthenticatedUser,
        title: str,
        description: str,
        starts_at: datetime,
        ends_at: datetime,
        location: str = "Community Hall",
        venue: str | None = None,
        location_label: str | None = None,
        province: str = "Bagmati",
        online_link: str | None = None,
        capacity: int | None = None,
        waitlist_enabled: bool = True,
        visibility: str = "public",
        status: str = "published",
        community_id: str | None = None,
        category: str = "civic",
        cover_image_url: str = "",
        announce_in_feed: bool = True,
    ) -> Event:
        """Create a new event, optionally bound to a community and published to community feed."""
        if ends_at <= starts_at:
            raise ValueError("ends_at must be strictly after starts_at.")

        slug = _slugify(title)
        event = Event(
            slug=slug,
            title=title.strip(),
            description=description.strip(),
            starts_at=starts_at,
            ends_at=ends_at,
            date_iso=starts_at.strftime("%Y-%m-%d"),
            start_time=starts_at.strftime("%I:%M %p"),
            end_time=ends_at.strftime("%I:%M %p"),
            location=location.strip(),
            venue=(venue or location).strip(),
            location_label=location_label or organizer.ward_label or "Ward Center",
            province=province or organizer.province or "Bagmati",
            online_link=online_link.strip() if online_link else None,
            organizer_user_id=organizer.id,
            organizer_name=organizer.name,
            organizer_role=organizer.role,
            community_id=community_id,
            capacity=capacity if (capacity is not None and capacity > 0) else None,
            waitlist_enabled=waitlist_enabled,
            visibility=visibility,
            status=status,
            category=category,
            cover_image_url=cover_image_url,
        )
        saved = self.repo.create(event)

        # Event community-feed integration via canonical PostService
        # TODO(contract: posts_interface v1): Events announced in a community use PostService with source_type='event'
        if announce_in_feed and community_id and status == "published" and self.post_service:
            feed_content = f"📅 Upcoming Event: {saved.title}\n\n{saved.description}\n\n📍 {saved.location} | 🕒 {saved.start_time}"
            self.post_service.create_community_post(
                community_id=community_id,
                author=organizer,
                content=feed_content,
                visibility="community",
                location_label=saved.location_label,
            )

        # Emit domain event if event_bus is present
        if self.event_bus and hasattr(self.event_bus, "publish"):
            self.event_bus.publish(
                event_name="event.published" if status == "published" else "event.created",
                actor_id=organizer.id,
                payload={
                    "event_id": saved.id,
                    "event_title": saved.title,
                    "community_id": community_id,
                    "organizer_name": organizer.name,
                    "starts_at": saved.starts_at.isoformat(),
                },
            )

        return saved

    def update_event(
        self,
        event_id: str,
        user: AuthenticatedUser,
        **updates: object,
    ) -> Event:
        """Update event details. Only organizer or admin is permitted."""
        event = self.repo.get_by_id(event_id)
        if not event:
            raise KeyError(f"Event '{event_id}' not found.")

        if event.organizer_user_id != user.id and user.role not in ("admin", "moderator"):
            raise PermissionError("Only the organizer or an administrator may update this event.")

        for key, value in updates.items():
            if hasattr(event, key) and key not in ("id", "created_at", "organizer_user_id"):
                setattr(event, key, value)

        return self.repo.update(event)

    def cancel_event(
        self,
        event_id: str,
        user: AuthenticatedUser,
        reason: str | None = None,
    ) -> Event:
        """Cancel an event and notify attendees."""
        event = self.repo.get_by_id(event_id)
        if not event:
            raise KeyError(f"Event '{event_id}' not found.")

        if event.organizer_user_id != user.id and user.role not in ("admin", "moderator"):
            raise PermissionError("Only the organizer or an administrator may cancel this event.")

        event.status = "cancelled"
        updated = self.repo.update(event)

        if self.event_bus and hasattr(self.event_bus, "publish"):
            self.event_bus.publish(
                event_name="event.cancelled",
                actor_id=user.id,
                payload={
                    "event_id": event.id,
                    "event_title": event.title,
                    "community_id": event.community_id,
                    "reason": reason or "Event cancelled by organizer.",
                },
            )

        return updated

    # -------------------------------------------------------------------------
    # RSVP and Waitlist Promotion
    # -------------------------------------------------------------------------

    def rsvp_event(
        self,
        event_id: str,
        user: AuthenticatedUser,
        status: str,
    ) -> tuple[EventRSVP, EventRSVP | None]:
        """RSVP to an event with capacity enforcement and automatic waitlist promotion.

        Returns:
            tuple[EventRSVP, EventRSVP | None]: (user_rsvp, promoted_waitlist_rsvp_if_any)
        """
        valid_statuses = ("going", "interested", "not_going", "waitlist")
        if status not in valid_statuses:
            raise ValueError(f"Invalid RSVP status '{status}'. Must be one of {valid_statuses}")

        event = self.repo.get_by_id(event_id)
        if not event:
            raise KeyError(f"Event '{event_id}' not found.")

        if event.status == "cancelled":
            raise ValueError("Cannot RSVP to a cancelled event.")

        existing_rsvp = self.repo.get_rsvp(event_id, user.id)
        old_status = existing_rsvp.status if existing_rsvp else None
        promoted_rsvp: EventRSVP | None = None

        target_status = status
        waitlist_position = None

        # Capacity logic when requesting "going"
        if status == "going":
            if event.capacity is not None:
                current_going = event.going_count
                # If user was already "going", they don't consume an extra slot
                if old_status != "going":
                    if current_going >= event.capacity:
                        if event.waitlist_enabled:
                            target_status = "waitlist"
                            waitlist_position = self.repo.get_max_waitlist_position(event.id) + 1
                        else:
                            raise ValueError(f"Event is at full capacity ({event.capacity}) and waitlist is closed.")

        # Persist or update the user's RSVP
        if existing_rsvp:
            existing_rsvp.status = target_status
            existing_rsvp.waitlist_position = waitlist_position
            existing_rsvp.user_name = user.name
            user_rsvp = self.repo.update_rsvp(existing_rsvp)
        else:
            new_rsvp = EventRSVP(
                event_id=event.id,
                user_id=user.id,
                user_name=user.name,
                status=target_status,
                waitlist_position=waitlist_position,
            )
            user_rsvp = self.repo.create_rsvp(new_rsvp)

        # Automatic waitlist promotion:
        # If user was previously "going" and is now leaving ("not_going" or "interested"),
        # and there is a waitlist, promote the next person in line.
        if old_status == "going" and target_status != "going" and event.capacity is not None:
            candidate = self.repo.get_next_waitlisted(event.id)
            if candidate:
                candidate.status = "going"
                candidate.waitlist_position = None
                promoted_rsvp = self.repo.update_rsvp(candidate)

                if self.event_bus and hasattr(self.event_bus, "publish"):
                    self.event_bus.publish(
                        event_name="event.waitlist_promoted",
                        actor_id=user.id,
                        payload={
                            "event_id": event.id,
                            "event_title": event.title,
                            "promoted_user_id": candidate.user_id,
                            "promoted_user_name": candidate.user_name,
                        },
                    )

        # Recompute counts
        self.repo.recompute_and_save_counts(event)
        return user_rsvp, promoted_rsvp

    def check_in_attendance(
        self,
        event_id: str,
        attendee_user_id: str,
        checker: AuthenticatedUser,
    ) -> EventRSVP:
        """Organizer or staff records attendee physical/virtual attendance."""
        event = self.repo.get_by_id(event_id)
        if not event:
            raise KeyError(f"Event '{event_id}' not found.")

        if event.organizer_user_id != checker.id and checker.role not in ("admin", "moderator"):
            raise PermissionError("Only organizers or administrators can check in attendees.")

        rsvp = self.repo.get_rsvp(event_id, attendee_user_id)
        if not rsvp:
            raise KeyError(f"User '{attendee_user_id}' has not RSVP'd to this event.")

        rsvp.checked_in = True
        rsvp.checked_in_at = datetime.now(timezone.utc)
        return self.repo.update_rsvp(rsvp)

    # -------------------------------------------------------------------------
    # Discovery Queries
    # -------------------------------------------------------------------------

    def list_upcoming_events(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        province: str | None = None,
        category: str | None = None,
        community_id: str | None = None,
    ) -> Sequence[Event]:
        return self.repo.list_upcoming(
            limit=limit,
            offset=offset,
            province=province,
            category=category,
            community_id=community_id,
        )

    def list_events_near_ward(
        self,
        ward_label: str,
        province: str | None = None,
        limit: int = 10,
    ) -> Sequence[Event]:
        return self.repo.list_near_ward(ward_label, province=province, limit=limit)

    def list_community_events(
        self,
        community_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> Sequence[Event]:
        return self.repo.list_by_community(community_id, limit=limit, offset=offset)
