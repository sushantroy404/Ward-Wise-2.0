"""Pydantic schemas for Community domain."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.app.modules.communities.models import (
    CommunityCategory,
    CommunityMemberRole,
    CommunityMembershipStatus,
    CommunityVisibility,
)


class CommunityRuleSchema(BaseModel):
    id: Optional[str] = None
    title: str = Field(min_length=2, max_length=150)
    description: str = Field(min_length=5, max_length=1000)
    order_index: int = 0

    model_config = ConfigDict(from_attributes=True)


class CommunityRuleCreate(BaseModel):
    title: str = Field(min_length=2, max_length=150)
    description: str = Field(min_length=5, max_length=1000)
    order_index: int = 0


class CommunityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=5, max_length=2000)
    category: CommunityCategory = CommunityCategory.CIVIC
    visibility: CommunityVisibility = CommunityVisibility.PUBLIC
    province: str = Field(default="Bagmati Province", max_length=100)
    location_label: str = Field(default="Dhulikhel, Ward 4", max_length=150)
    ward_number: Optional[int] = None
    cover_image_url: Optional[str] = None
    rules: Optional[List[CommunityRuleCreate]] = None


class CommunityUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, min_length=5, max_length=2000)
    category: Optional[CommunityCategory] = None
    visibility: Optional[CommunityVisibility] = None
    province: Optional[str] = Field(default=None, max_length=100)
    location_label: Optional[str] = Field(default=None, max_length=150)
    ward_number: Optional[int] = None
    cover_image_url: Optional[str] = None


class CommunityResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str
    category: CommunityCategory
    visibility: CommunityVisibility
    province: str
    location_label: str
    ward_number: Optional[int] = None
    cover_image_url: Optional[str] = None
    member_count: int
    creator_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunityDetailResponse(CommunityResponse):
    rules: List[CommunityRuleSchema] = Field(default_factory=list)
    user_membership_status: Optional[str] = None
    user_role: Optional[str] = None


class MembershipResponse(BaseModel):
    id: str
    community_id: str
    user_id: str
    role: CommunityMemberRole
    status: CommunityMembershipStatus
    created_at: datetime
    updated_at: datetime
    banned_at: Optional[datetime] = None
    banned_reason: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RoleChangeRequest(BaseModel):
    new_role: CommunityMemberRole


class BanUserRequest(BaseModel):
    reason: Optional[str] = Field(default="Violation of community rules", max_length=255)


class TransferOwnershipRequest(BaseModel):
    target_user_id: str


class CommunityReportCreate(BaseModel):
    target_type: str = Field(default="post", description="'post' | 'member' | 'comment'")
    target_id: str
    reason: str = Field(min_length=3, max_length=100)
    details: Optional[str] = Field(default=None, max_length=1000)


class CommunityReportResponse(BaseModel):
    id: str
    community_id: str
    reporter_id: str
    target_type: str
    target_id: str
    reason: str
    details: Optional[str] = None
    status: str
    resolved_by_id: Optional[str] = None
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunityModerationActionRequest(BaseModel):
    resolution_notes: Optional[str] = Field(default=None, max_length=1000)


class RemoveCommunityPostRequest(BaseModel):
    reason: Optional[str] = Field(default="Violation of community guidelines", max_length=255)


class CommunityModerationLogResponse(BaseModel):
    id: str
    community_id: str
    actor_id: str
    action: str
    target_type: str
    target_id: str
    reason: Optional[str] = None
    details: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunityVisibilityUpdateRequest(BaseModel):
    visibility: CommunityVisibility

    target_user_id: str
