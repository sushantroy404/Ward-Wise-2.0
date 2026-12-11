"""Pydantic schemas for the Events domain."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.events.models import EventStatus, EventVisibility, RSVPStatus


class EventCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=5, max_length=5000)
    starts_at: datetime
    ends_at: datetime
    location: str = Field(min_length=2, max_length=255)
    ward_number: Optional[int] = None
    municipality: str = Field(default="Dhulikhel", max_length=100)
    online_link: Optional[str] = None
    cover_image_url: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=50)
    capacity: Optional[int] = Field(default=None, ge=1)
    community_id: Optional[str] = None
    visibility: EventVisibility = EventVisibility.PUBLIC
    status: EventStatus = EventStatus.PUBLISHED
    announce_to_community: bool = True


class EventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    description: Optional[str] = Field(default=None, min_length=5, max_length=5000)
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None
    location: Optional[str] = Field(default=None, min_length=2, max_length=255)
    ward_number: Optional[int] = None
    municipality: Optional[str] = Field(default=None, max_length=100)
    online_link: Optional[str] = None
    cover_image_url: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=50)
    capacity: Optional[int] = Field(default=None, ge=1)
    visibility: Optional[EventVisibility] = None
    status: Optional[EventStatus] = None


class RSVPCreate(BaseModel):
    status: RSVPStatus = RSVPStatus.GOING


class AttendeeItem(BaseModel):
    user_id: str
    username: Optional[str] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    status: RSVPStatus
    checked_in: bool
    checked_in_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CheckInRequest(BaseModel):
    target_user_id: str


class RSVPResponse(BaseModel):
    id: str
    event_id: str
    user_id: str
    status: RSVPStatus
    checked_in: bool
    checked_in_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventResponse(BaseModel):
    id: str
    community_id: Optional[str] = None
    organizer_id: str
    title: str
    description: str
    starts_at: datetime
    ends_at: datetime
    location: str
    ward_number: Optional[int] = None
    municipality: str
    online_link: Optional[str] = None
    cover_image_url: Optional[str] = None
    category: Optional[str] = None
    capacity: Optional[int] = None
    visibility: EventVisibility
    status: EventStatus
    going_count: int
    interested_count: int
    waitlist_count: int
    post_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    # Viewer specific
    user_rsvp_status: Optional[RSVPStatus] = None
    user_checked_in: Optional[bool] = None

    model_config = ConfigDict(from_attributes=True)
