"""Pydantic schemas for Civic and Community Events, RSVPs, and Attendance.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EventCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(default="", max_length=5000)
    starts_at: datetime
    ends_at: datetime
    location: str = Field(default="Community Hall", max_length=200)
    venue: str | None = Field(default=None, max_length=200)
    location_label: str | None = Field(default=None, max_length=160)
    province: str = Field(default="Bagmati", max_length=80)
    online_link: str | None = Field(default=None, max_length=500)
    capacity: int | None = Field(default=None, ge=1)
    waitlist_enabled: bool = True
    visibility: str = Field(default="public", pattern="^(public|private|restricted)$")
    status: str = Field(default="published", pattern="^(draft|published)$")
    community_id: str | None = None
    category: str = Field(default="civic", max_length=40)
    cover_image_url: str = Field(default="", max_length=500)
    announce_in_feed: bool = True


class EventUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location: str | None = Field(default=None, max_length=200)
    venue: str | None = Field(default=None, max_length=200)
    location_label: str | None = Field(default=None, max_length=160)
    province: str | None = Field(default=None, max_length=80)
    online_link: str | None = Field(default=None, max_length=500)
    capacity: int | None = Field(default=None, ge=1)
    waitlist_enabled: bool | None = None
    visibility: str | None = Field(default=None, pattern="^(public|private|restricted)$")
    status: str | None = Field(default=None, pattern="^(draft|published|cancelled)$")
    category: str | None = Field(default=None, max_length=40)
    cover_image_url: str | None = Field(default=None, max_length=500)


class EventCancelRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    reason: str | None = Field(default="Cancelled by organizer.", max_length=500)


class EventRSVPRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    status: str = Field(..., pattern="^(going|interested|not_going|waitlist)$")


class CheckInRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    user_id: str = Field(..., min_length=1, max_length=64)


class EventRSVPResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    user_id: str
    user_name: str
    status: str
    waitlist_position: int | None = None
    checked_in: bool = False
    checked_in_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AttendeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    user_name: str
    status: str
    waitlist_position: int | None = None
    checked_in: bool = False
    checked_in_at: datetime | None = None
    created_at: datetime


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    description: str
    cover_image_url: str
    category: str
    starts_at: datetime
    ends_at: datetime
    date_iso: str
    start_time: str
    end_time: str
    location: str
    venue: str
    location_label: str
    province: str
    online_link: str | None = None
    organizer_user_id: str
    organizer_name: str
    organizer_role: str | None = None
    community_id: str | None = None
    visibility: str
    status: str
    capacity: int | None = None
    waitlist_enabled: bool = True
    going_count: int = 0
    interested_count: int = 0
    waitlist_count: int = 0
    is_featured: bool = False
    user_rsvp_status: str | None = None
    user_waitlist_position: int | None = None
    created_at: datetime
    updated_at: datetime


class EventListResponse(BaseModel):
    items: list[EventResponse]
    total: int
