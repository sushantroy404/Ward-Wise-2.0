"""Pydantic schemas for Ward Events and RSVP / Attendance."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


EventCategory = Literal[
    "civic", "community", "education", "technology", "culture", "environment"
]
EventRsvpStatus = Literal["none", "interested", "going"]
EventLifecycleStatus = Literal["scheduled", "cancelled", "completed"]


class EventCommunityRef(BaseModel):
    id: str
    name: str
    slug: str


class WardEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    description: str
    cover_image_url: str
    category: EventCategory
    date_iso: str
    start_time: str
    end_time: str
    venue: str
    location_label: str
    province: str
    organizer_user_id: str
    organizer_name: str
    organizer_role: str | None = None
    community: EventCommunityRef | None = None
    going_count: int
    interested_count: int
    rsvp_status: EventRsvpStatus = "none"
    checked_in: bool = False
    is_featured: bool = False
    status: EventLifecycleStatus = "scheduled"


class WardEventCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=5, max_length=3000)
    category: EventCategory
    date_iso: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    start_time: str = Field(min_length=2, max_length=20)
    end_time: str = Field(min_length=2, max_length=20)
    venue: str = Field(min_length=2, max_length=200)
    location_label: str = Field(min_length=2, max_length=160)
    province: str = Field(min_length=2, max_length=80)
    organizer_name: str | None = Field(default=None, max_length=160)
    organizer_role: str | None = Field(default=None, max_length=80)
    community_id: str | None = None
    cover_image_url: str = ""
    is_featured: bool = False


class EventRsvpUpdate(BaseModel):
    status: EventRsvpStatus


class EventAttendeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    user_name: str
    status: EventRsvpStatus
    checked_in: bool
    checked_in_at: datetime | None = None
    updated_at: datetime


class EventCheckInRequest(BaseModel):
    user_id: str | None = None
