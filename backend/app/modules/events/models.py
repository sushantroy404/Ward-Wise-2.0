"""Event domain models and enums."""

from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class EventVisibility(str, Enum):
    """Visibility scope of an event."""
    PUBLIC = "public"
    COMMUNITY_ONLY = "community_only"
    RESTRICTED = "restricted"


class EventStatus(str, Enum):
    """Lifecycle status of an event."""
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"


class RSVPStatus(str, Enum):
    """RSVP status types."""
    GOING = "going"
    INTERESTED = "interested"
    NOT_GOING = "not_going"
    WAITLIST = "waitlist"


class Event(BaseModel):
    """Event entity."""
    __tablename__ = "events"

    community_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("communities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    organizer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    ward_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    municipality: Mapped[str] = mapped_column(String(100), default="Dhulikhel", nullable=False)
    online_link: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    cover_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    capacity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    visibility: Mapped[EventVisibility] = mapped_column(
        SAEnum(EventVisibility, name="event_visibility", native_enum=False),
        default=EventVisibility.PUBLIC,
        nullable=False,
        index=True,
    )
    status: Mapped[EventStatus] = mapped_column(
        SAEnum(EventStatus, name="event_status", native_enum=False),
        default=EventStatus.PUBLISHED,
        nullable=False,
        index=True,
    )

    # Denormalized counter caches
    going_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    interested_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    waitlist_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Linked canonical post in feed (source_type='event', source_id=event.id)
    post_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)

    # Relationships
    rsvps: Mapped[List["EventRSVP"]] = relationship(
        "EventRSVP", back_populates="event", cascade="all, delete-orphan"
    )


class EventRSVP(BaseModel):
    """Event RSVP registration."""
    __tablename__ = "event_rsvps"
    __table_args__ = (
        UniqueConstraint("event_id", "user_id", name="uq_event_rsvps_event_user"),
    )

    event_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[RSVPStatus] = mapped_column(
        SAEnum(RSVPStatus, name="rsvp_status", native_enum=False),
        default=RSVPStatus.GOING,
        nullable=False,
        index=True,
    )
    checked_in: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    checked_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    checked_in_by_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)

    # Relationships
    event: Mapped["Event"] = relationship("Event", back_populates="rsvps")
