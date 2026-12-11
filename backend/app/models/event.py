"""SQLAlchemy domain models for Civic & Community Events and RSVP / Attendance.

Owned by Person 2 (Communities & Engagement).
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

from app.services.p2_contracts import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid4())


class WardEvent(Base):
    """Civic, ward, or community event."""

    __tablename__ = "ward_events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover_image_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    date_iso: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    start_time: Mapped[str] = mapped_column(String(20), nullable=False)
    end_time: Mapped[str] = mapped_column(String(20), nullable=False)
    venue: Mapped[str] = mapped_column(String(200), nullable=False)
    location_label: Mapped[str] = mapped_column(String(160), nullable=False)
    province: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    # TODO(contract: users_table v1): Add ForeignKey("users.id") in integrated migration.
    organizer_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    organizer_name: Mapped[str] = mapped_column(String(160), nullable=False)
    organizer_role: Mapped[str | None] = mapped_column(String(80), nullable=True)
    community_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("communities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    going_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    interested_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="scheduled")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    rsvps: Mapped[list[EventRsvp]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class EventRsvp(Base):
    """Per-user RSVP and check-in attendance record for a WardEvent."""

    __tablename__ = "event_rsvps"
    __table_args__ = (UniqueConstraint("event_id", "user_id", name="uq_event_rsvp_user"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    event_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("ward_events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # TODO(contract: users_table v1): Add ForeignKey("users.id") in integrated migration.
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="none")
    checked_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    event: Mapped[WardEvent] = relationship(back_populates="rsvps")
