"""Events, RSVP, and Attendance service.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.community import Community, CommunityMembership
from app.models.event import EventRsvp, WardEvent
from app.schemas.event import (
    EventAttendeeOut,
    EventCommunityRef,
    EventRsvpStatus,
    WardEventCreate,
    WardEventOut,
)
from app.schemas.notification import NotificationTriggerCreate
from app.services.notifications.service import emit_notification
from app.services.p2_contracts import AuthenticatedUser, NotificationDispatcherProtocol


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "event"


def _unique_slug(db: Session, title: str) -> str:
    base = _slugify(title)
    candidate = base
    suffix = 2
    while db.scalar(select(WardEvent.id).where(WardEvent.slug == candidate)) is not None:
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def _get_event_or_404(db: Session, event_id_or_slug: str) -> WardEvent:
    event = db.scalar(
        select(WardEvent).where(
            (WardEvent.id == event_id_or_slug) | (WardEvent.slug == event_id_or_slug)
        )
    )
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found.")
    return event


def _build_event_out(db: Session, event: WardEvent, viewer_id: str | None = None) -> WardEventOut:
    community_ref = None
    if event.community_id:
        comm = db.scalar(select(Community).where(Community.id == event.community_id))
        if comm:
            community_ref = EventCommunityRef(id=comm.id, name=comm.name, slug=comm.slug)

    rsvp_status: EventRsvpStatus = "none"
    checked_in = False
    if viewer_id:
        rsvp = db.scalar(
            select(EventRsvp).where(
                EventRsvp.event_id == event.id, EventRsvp.user_id == viewer_id
            )
        )
        if rsvp:
            rsvp_status = rsvp.status  # type: ignore[assignment]
            checked_in = rsvp.checked_in

    return WardEventOut(
        id=event.id,
        slug=event.slug,
        title=event.title,
        description=event.description,
        cover_image_url=event.cover_image_url,
        category=event.category,  # type: ignore[arg-type]
        date_iso=event.date_iso,
        start_time=event.start_time,
        end_time=event.end_time,
        venue=event.venue,
        location_label=event.location_label,
        province=event.province,
        organizer_user_id=event.organizer_user_id,
        organizer_name=event.organizer_name,
        organizer_role=event.organizer_role,
        community=community_ref,
        going_count=event.going_count,
        interested_count=event.interested_count,
        rsvp_status=rsvp_status,
        checked_in=checked_in,
        is_featured=event.is_featured,
        status=event.status,  # type: ignore[arg-type]
    )


def list_events(
    db: Session,
    *,
    viewer_id: str | None = None,
    category: str | None = None,
    province: str | None = None,
    community_id: str | None = None,
    featured_only: bool = False,
    query: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[WardEventOut]:
    stmt = select(WardEvent)
    if category and category != "all":
        stmt = stmt.where(WardEvent.category == category)
    if province and province != "all":
        stmt = stmt.where(WardEvent.province == province)
    if community_id:
        stmt = stmt.where(WardEvent.community_id == community_id)
    if featured_only:
        stmt = stmt.where(WardEvent.is_featured.is_(True))
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(
            WardEvent.title.ilike(pattern)
            | WardEvent.description.ilike(pattern)
            | WardEvent.venue.ilike(pattern)
            | WardEvent.location_label.ilike(pattern)
        )
    rows = db.scalars(stmt.order_by(WardEvent.date_iso.asc()).offset(offset).limit(limit)).all()
    return [_build_event_out(db, row, viewer_id) for row in rows]


def get_event(db: Session, event_id_or_slug: str, *, viewer_id: str | None = None) -> WardEventOut:
    event = _get_event_or_404(db, event_id_or_slug)
    return _build_event_out(db, event, viewer_id)


def create_event(
    db: Session,
    payload: WardEventCreate,
    organizer: AuthenticatedUser,
    *,
    dispatcher: NotificationDispatcherProtocol | None = None,
) -> WardEventOut:
    community: Community | None = None
    if payload.community_id:
        community = db.scalar(select(Community).where(Community.id == payload.community_id))
        if community is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Linked community not found."
            )

    event = WardEvent(
        slug=_unique_slug(db, payload.title),
        title=payload.title.strip(),
        description=payload.description.strip(),
        cover_image_url=payload.cover_image_url,
        category=payload.category,
        date_iso=payload.date_iso,
        start_time=payload.start_time,
        end_time=payload.end_time,
        venue=payload.venue.strip(),
        location_label=payload.location_label.strip(),
        province=payload.province.strip(),
        organizer_user_id=organizer.id,
        organizer_name=(payload.organizer_name or organizer.name).strip(),
        organizer_role=payload.organizer_role,
        community_id=community.id if community else None,
        is_featured=payload.is_featured,
    )
    db.add(event)
    db.flush()

    if community is not None:
        members = db.scalars(
            select(CommunityMembership).where(
                CommunityMembership.community_id == community.id,
                CommunityMembership.status == "joined",
                CommunityMembership.user_id != organizer.id,
            )
        ).all()
        for member in members:
            emit_notification(
                db,
                NotificationTriggerCreate(
                    recipient_user_id=member.user_id,
                    category="event",
                    actor_user_id=organizer.id,
                    actor_name=organizer.name,
                    actor_label=community.name,
                    message_middle="scheduled a new event:",
                    context_label=event.title,
                    target_to="/events",
                ),
                dispatcher=dispatcher,
                commit=False,
            )

    db.commit()
    db.refresh(event)
    return _build_event_out(db, event, organizer.id)


def update_rsvp(
    db: Session,
    event_id_or_slug: str,
    next_status: EventRsvpStatus,
    user: AuthenticatedUser,
    *,
    dispatcher: NotificationDispatcherProtocol | None = None,
) -> WardEventOut:
    event = _get_event_or_404(db, event_id_or_slug)
    rsvp = db.scalar(
        select(EventRsvp).where(EventRsvp.event_id == event.id, EventRsvp.user_id == user.id)
    )
    prev_status: EventRsvpStatus = rsvp.status if rsvp else "none"  # type: ignore[assignment]

    if prev_status == "going" and event.going_count > 0:
        event.going_count -= 1
    elif prev_status == "interested" and event.interested_count > 0:
        event.interested_count -= 1

    if next_status == "going":
        event.going_count += 1
    elif next_status == "interested":
        event.interested_count += 1

    if rsvp is None:
        rsvp = EventRsvp(
            event_id=event.id,
            user_id=user.id,
            user_name=user.name,
            status=next_status,
        )
    else:
        rsvp.status = next_status
        rsvp.user_name = user.name
        if next_status == "none":
            rsvp.checked_in = False
            rsvp.checked_in_at = None

    db.add(rsvp)
    db.add(event)

    if next_status == "going" and prev_status != "going":
        emit_notification(
            db,
            NotificationTriggerCreate(
                recipient_user_id=event.organizer_user_id,
                category="event",
                actor_user_id=user.id,
                actor_name=user.name,
                actor_avatar_url=user.avatar_url,
                actor_label=user.name,
                message_middle="is going to",
                context_label=event.title,
                target_to="/events",
            ),
            dispatcher=dispatcher,
            commit=False,
        )

    db.commit()
    db.refresh(event)
    return _build_event_out(db, event, user.id)


def list_attendees(
    db: Session,
    event_id_or_slug: str,
    *,
    status_filter: EventRsvpStatus | None = None,
) -> list[EventAttendeeOut]:
    event = _get_event_or_404(db, event_id_or_slug)
    stmt = select(EventRsvp).where(
        EventRsvp.event_id == event.id, EventRsvp.status != "none"
    )
    if status_filter and status_filter != "none":
        stmt = stmt.where(EventRsvp.status == status_filter)
    rows = db.scalars(stmt.order_by(EventRsvp.updated_at.desc())).all()
    return [EventAttendeeOut.model_validate(r) for r in rows]


def check_in_attendee(
    db: Session,
    event_id_or_slug: str,
    target_user_id: str | None,
    actor: AuthenticatedUser,
) -> EventAttendeeOut:
    event = _get_event_or_404(db, event_id_or_slug)
    attendee_id = target_user_id or actor.id
    if attendee_id != actor.id and actor.id != event.organizer_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the event organizer can check in other attendees.",
        )

    rsvp = db.scalar(
        select(EventRsvp).where(
            EventRsvp.event_id == event.id,
            EventRsvp.user_id == attendee_id,
            EventRsvp.status.in_(("going", "interested")),
        )
    )
    if rsvp is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendee has no active RSVP for this event.",
        )
    rsvp.checked_in = True
    rsvp.checked_in_at = _utcnow()
    db.add(rsvp)
    db.commit()
    db.refresh(rsvp)
    return EventAttendeeOut.model_validate(rsvp)
