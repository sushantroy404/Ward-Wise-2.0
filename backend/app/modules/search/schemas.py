"""Pydantic schemas for the Search domain."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from backend.app.modules.communities.schemas import CommunityResponse
from backend.app.modules.events.schemas import EventResponse


class SearchUserItem(BaseModel):
    id: str
    username: str
    full_name: str
    avatar_url: Optional[str] = None
    ward_number: Optional[int] = None


class SearchPostItem(BaseModel):
    id: str
    body: str
    author_id: Optional[str] = None
    source_type: str
    ward_number: Optional[int] = None


class SearchResultItem(BaseModel):
    id: str
    type: Literal["community", "event", "post", "user"]
    title: str
    description: str
    url_slug_or_id: str
    ward_number: Optional[int] = None
    extra: Optional[dict] = None


class SearchResponse(BaseModel):
    query: str
    total: int
    communities: List[CommunityResponse] = Field(default_factory=list)
    events: List[EventResponse] = Field(default_factory=list)
    users: List[SearchUserItem] = Field(default_factory=list)
    posts: List[SearchPostItem] = Field(default_factory=list)
    items: List[SearchResultItem] = Field(default_factory=list)


class SuggestionItem(BaseModel):
    text: str
    type: Literal["community", "event", "user"]
    id: str
