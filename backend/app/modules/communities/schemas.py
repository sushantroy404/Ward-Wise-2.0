"""Pydantic schemas and standard envelope for Communities and Engagement API.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar
from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


# ---------------------------------------------------------------------------
# Standard Envelope
# ---------------------------------------------------------------------------

class StandardResponse(BaseModel, Generic[T]):
    data: T
    meta: dict[str, Any] = Field(default_factory=dict)
    error: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# Community Request / Response
# ---------------------------------------------------------------------------

class RuleItem(BaseModel):
    title: str = Field(..., max_length=160)
    description: str = Field(..., max_length=1000)


class CommunityCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    description: str = Field(..., max_length=2000)
    category: str = Field(default="civic", max_length=40)
    province: str = Field(default="Bagmati Province", max_length=80)
    location_label: str = Field(default="Ward Center", max_length=160)
    access_type: str = Field(default="public", pattern="^(public|private|restricted)$")
    cover_image_url: str = Field(default="", max_length=500)
    rules: list[RuleItem] = Field(default_factory=list)


class CommunityUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = Field(default=None, max_length=40)
    province: str | None = Field(default=None, max_length=80)
    location_label: str | None = Field(default=None, max_length=160)
    cover_image_url: str | None = Field(default=None, max_length=500)


class CommunityVisibilityRequest(BaseModel):
    access_type: str = Field(..., pattern="^(public|private|restricted)$")


class CommunityResponse(BaseModel):
    id: str
    slug: str
    name: str
    description: str
    category: str
    cover_image_url: str
    location_label: str
    province: str
    access_type: str
    member_count: int
    posts_per_day: float
    created_by_user_id: str
    created_at: datetime
    updated_at: datetime
    viewer_role: str | None = None
    viewer_status: str | None = None

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Membership Request / Response
# ---------------------------------------------------------------------------

class MemberRoleChangeRequest(BaseModel):
    role: str = Field(..., pattern="^(owner|admin|moderator|member)$")


class MemberInviteRequest(BaseModel):
    user_id: str
    user_name: str | None = None
    role: str = Field(default="member", pattern="^(admin|moderator|member)$")


class OwnershipTransferRequest(BaseModel):
    new_owner_user_id: str


class CommunityMembershipResponse(BaseModel):
    id: str
    community_id: str
    user_id: str
    user_name: str
    user_avatar_url: str | None = None
    role: str
    role_label: str | None = None
    status: str
    location_label: str | None = None
    joined_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Rules Request / Response
# ---------------------------------------------------------------------------

class CommunityRuleCreateRequest(BaseModel):
    title: str = Field(..., max_length=160)
    description: str = Field(..., max_length=1000)


class CommunityRuleUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    position: int | None = Field(default=None, ge=1)


class CommunityRuleResponse(BaseModel):
    id: str
    community_id: str
    position: int
    title: str
    description: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Moderation & Reports Request / Response
# ---------------------------------------------------------------------------

class CreateReportRequest(BaseModel):
    target_type: str = Field(..., pattern="^(post|comment|user|announcement)$")
    target_id: str
    reason: str = Field(..., min_length=5, max_length=1000)


class ResolveReportRequest(BaseModel):
    status: str = Field(..., pattern="^(resolved|dismissed)$")
    resolution_note: str | None = Field(default=None, max_length=1000)


class RemovePostRequest(BaseModel):
    reason: str = Field(default="Violates community guidelines", max_length=500)


class CommunityReportResponse(BaseModel):
    id: str
    community_id: str
    reporter_user_id: str
    target_type: str
    target_id: str
    reason: str
    status: str
    resolved_by_user_id: str | None = None
    resolution_note: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class CommunityModerationActionResponse(BaseModel):
    id: str
    community_id: str
    actor_user_id: str
    target_type: str
    target_id: str
    action: str
    reason: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Feed Integration Request / Response
# ---------------------------------------------------------------------------

class CommunityPostCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    location_label: str | None = None
    media_url: str | None = None


CommunityFeedPostRequest = CommunityPostCreateRequest
