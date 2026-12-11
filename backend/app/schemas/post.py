from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.post import PostScope, PostVisibility


class PostMediaSchema(BaseModel):
    type: str = Field("image", description="'image' | 'video'")
    url: str
    alt: Optional[str] = "Post attachment"
    variant: Optional[str] = "full"
    categoryLabel: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class PostAuthorSummary(BaseModel):
    id: str
    name: str
    avatarUrl: Optional[str] = None
    profileTo: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class PostCommunityRef(BaseModel):
    id: str
    name: str
    to: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class PostCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    visibility: PostVisibility = PostVisibility.PUBLIC
    scope: PostScope = PostScope.NATIONAL
    location_label: Optional[str] = None
    ward_number: Optional[int] = None
    municipality: Optional[str] = None
    community_id: Optional[str] = None
    media: Optional[PostMediaSchema] = None


class PostUpdate(BaseModel):
    content: Optional[str] = Field(None, min_length=1, max_length=5000)
    visibility: Optional[PostVisibility] = None
    scope: Optional[PostScope] = None
    location_label: Optional[str] = None
    media: Optional[PostMediaSchema] = None


class PostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    author: PostAuthorSummary
    community: Optional[PostCommunityRef] = None
    content: str
    visibility: PostVisibility
    scope: PostScope
    locationLabel: Optional[str] = None
    wardNumber: Optional[int] = None
    municipality: Optional[str] = None
    media: Optional[PostMediaSchema] = None
    likeCount: int = 0
    commentCount: int = 0
    shareCount: int = 0
    isLiked: bool = False
    isSaved: bool = False
    geminiSummary: Optional[str] = None
    createdAt: datetime
    createdAtLabel: str


class FeedFilterParams(BaseModel):
    scope: Optional[str] = None  # all, national, ward, community
    ward_number: Optional[int] = None
    municipality: Optional[str] = None
    community_id: Optional[str] = None
    page: int = 1
    page_size: int = 20
