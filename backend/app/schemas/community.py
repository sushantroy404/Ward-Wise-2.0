"""Pydantic schemas for Communities, Memberships, Moderation, and Community Feeds."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


CommunityAccessType = Literal["public", "private", "restricted"]
MembershipStatus = Literal["not_joined", "joined", "request_pending", "banned", "left"]
CommunityCategory = Literal[
    "civic", "local", "education", "technology", "culture", "environment"
]
CommunityMemberRole = Literal["admin", "moderator", "member"]
ModerationActionType = Literal[
    "warn",
    "mute",
    "ban",
    "unban",
    "approve_member",
    "reject_member",
    "remove_post",
    "pin_announcement",
    "unpin_announcement",
    "promote_moderator",
    "demote_member",
]
ReportTargetType = Literal["post", "comment", "member"]
ReportStatus = Literal["open", "resolved", "dismissed"]


class CommunityAdminOut(BaseModel):
    id: str
    name: str
    role: str
    avatar_url: str | None = None


class CommunityAnnouncementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    community_id: str
    author_user_id: str
    author_name: str
    author_role: str | None = None
    title: str
    body: str
    is_pinned: bool
    created_at: datetime


class CommunityAnnouncementCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    body: str = Field(min_length=2, max_length=4000)
    is_pinned: bool = False


class CommunityMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    community_id: str
    user_id: str
    name: str
    role: CommunityMemberRole
    role_label: str | None = None
    status: MembershipStatus
    location_label: str | None = None
    avatar_url: str | None = None
    joined_at: datetime


class CommunityEventSummaryOut(BaseModel):
    id: str
    slug: str
    title: str
    date_iso: str
    start_time: str
    end_time: str
    location_label: str
    going_count: int
    interested_count: int


class CommunityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str
    category: CommunityCategory
    cover_image_url: str
    location_label: str
    province: str
    member_count: int
    posts_per_day: float
    access_type: CommunityAccessType
    membership_status: MembershipStatus = "not_joined"
    admins: list[CommunityAdminOut] = Field(default_factory=list)
    pinned_announcement: CommunityAnnouncementOut | None = None


class CommunityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=5, max_length=2000)
    category: CommunityCategory
    province: str = Field(min_length=2, max_length=80)
    location_label: str = Field(min_length=2, max_length=160)
    access_type: CommunityAccessType = "public"
    cover_image_url: str = ""
    rules: list[str] = Field(default_factory=list)


class CommunityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, min_length=5, max_length=2000)
    category: CommunityCategory | None = None
    province: str | None = Field(default=None, min_length=2, max_length=80)
    location_label: str | None = Field(default=None, min_length=2, max_length=160)
    access_type: CommunityAccessType | None = None
    cover_image_url: str | None = None


class MembershipUpdateRequest(BaseModel):
    action: Literal["join", "leave"]


class CommunityPostOut(BaseModel):
    """Community feed item projected from Person 1's canonical post interface."""

    id: str
    author_id: str
    author_name: str
    author_avatar_url: str | None = None
    community_id: str | None = None
    community_name: str | None = None
    community_slug: str | None = None
    created_at: datetime
    location_label: str | None = None
    visibility: str
    content: str
    media_type: str | None = None
    media_url: str | None = None
    media_alt: str | None = None
    like_count: int = 0
    comment_count: int = 0
    share_count: int = 0
    is_liked: bool = False
    is_saved: bool = False


class CommunityPostCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)
    visibility: Literal["public", "community", "ward"] = "community"
    location_label: str | None = Field(default=None, max_length=160)
    media_url: str | None = Field(default=None, max_length=500)


class CommunityDetailOut(BaseModel):
    community: CommunityOut
    posts: list[CommunityPostOut]
    announcements: list[CommunityAnnouncementOut]
    members: list[CommunityMemberOut]
    events: list[CommunityEventSummaryOut]
    rules: list[str]


class ModerationActionCreate(BaseModel):
    target_type: Literal["member", "post", "comment", "announcement"]
    target_id: str = Field(min_length=1, max_length=64)
    action: ModerationActionType
    reason: str | None = Field(default=None, max_length=1000)


class ModerationActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    community_id: str
    actor_user_id: str
    target_type: str
    target_id: str
    action: str
    reason: str | None = None
    created_at: datetime


class CommunityReportCreate(BaseModel):
    target_type: ReportTargetType
    target_id: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=3, max_length=1000)


class CommunityReportResolve(BaseModel):
    status: Literal["resolved", "dismissed"]
    resolution_note: str | None = Field(default=None, max_length=1000)


class CommunityReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    community_id: str
    reporter_user_id: str
    target_type: str
    target_id: str
    reason: str
    status: ReportStatus
    resolved_by_user_id: str | None = None
    resolution_note: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None
