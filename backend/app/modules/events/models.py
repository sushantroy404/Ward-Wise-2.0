"""SQLAlchemy domain models for Civic & Community Events, RSVP, Waitlist, and Attendance.

Owned by Person 2 (Communities & Engagement).
Note: Do NOT register centrally in Person 1's Base registry yet.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

# TODO(contract: db_base v1): Replace with `from app.db.base import Base` once P1 lands it.
from app.services.p2_contracts import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid4())


class Event(Base):
    """Civic, ward, or community event with capacity, waitlist, and attendance."""

    __tablename__ = "ward_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover_image_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="civic", index=True)

    # Timezone-aware datetimes
    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, index=True
    )
    ends_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    # Legacy / frontend string helper representations
    date_iso: Mapped[str] = mapped_column(String(16), nullable=False, default="", index=True)
    start_time: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    end_time: Mapped[str] = mapped_column(String(20), nullable=False, default="")

    # Physical / virtual location
    location: Mapped[str] = mapped_column(String(200), nullable=False, default="Community Hall")
    venue: Mapped[str] = mapped_column(String(200), nullable=False, default="Community Hall")
    location_label: Mapped[str] = mapped_column(String(160), nullable=False, default="Ward Center")
    province: Mapped[str] = mapped_column(String(80), nullable=False, default="Bagmati", index=True)
    online_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Organizer and community attribution
    # TODO(contract: users_table v1): Attach ForeignKey("users.id") in P1 Alembic migration.
    organizer_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    organizer_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    organizer_role: Mapped[str | None] = mapped_column(String(80), nullable=True)
    community_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("communities.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Visibility & Status: draft | published | cancelled
    visibility: Mapped[str] = mapped_column(String(24), nullable=False, default="public", index=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="published", index=True)

    # Capacity and waitlist management
    capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    waitlist_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    going_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interested_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    waitlist_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    rsvps: Mapped[list[EventRSVP]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


# Backward-compatible alias
WardEvent = Event


class EventRSVP(Base):
    """Per-user RSVP (going, interested, not_going, waitlist) and check-in attendance."""

    __tablename__ = "event_rsvps"
    __table_args__ = (UniqueConstraint("event_id", "user_id", name="uq_event_rsvp_user"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    event_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("ward_events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # TODO(contract: users_table v1): Attach ForeignKey("users.id") in P1 Alembic migration.
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    
    # Status: going | interested | not_going | waitlist
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="going")
    waitlist_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Attendance check-in
    checked_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    event: Mapped[Event] = relationship(back_populates="rsvps")


# Backward-compatible alias
EventRsvp = EventRSVP
