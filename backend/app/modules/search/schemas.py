"""Pydantic schemas for Unified Search and Autocomplete Suggestions.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SearchCommunityResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str
    category: str
    member_count: int
    location_label: str
    province: str
    visibility: str
    avatar_url: str | None = None


class SearchEventResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    description: str
    category: str
    starts_at: str
    date_iso: str
    location: str
    location_label: str
    province: str
    going_count: int
    visibility: str


class SearchUserResult(BaseModel):
    id: str
    name: str
    avatar_url: str | None = None
    ward_label: str | None = None
    role: str = "citizen"


class SearchPostResult(BaseModel):
    id: str
    content: str
    author_name: str
    community_id: str | None = None
    community_name: str | None = None
    location_label: str | None = None
    created_at: str
    like_count: int = 0
    comment_count: int = 0
    category: str | None = None


class SearchNoticeResult(BaseModel):
    id: str
    title: str | None = None
    content: str
    author_name: str
    location_label: str | None = None
    created_at: str
    category: str = "government_notice"
    media_url: str | None = None


class UnifiedSearchResponse(BaseModel):
    query: str
    total_results: int
    communities: list[SearchCommunityResult] = Field(default_factory=list)
    events: list[SearchEventResult] = Field(default_factory=list)
    users: list[SearchUserResult] = Field(default_factory=list)
    posts: list[SearchPostResult] = Field(default_factory=list)
    notices: list[SearchNoticeResult] = Field(default_factory=list)


class SuggestionItem(BaseModel):
    type: str  # "community" | "event" | "user"
    id: str
    title: str
    slug: str | None = None
    category: str | None = None
    subtitle: str
    url: str


class SuggestionResponse(BaseModel):
    query: str
    suggestions: list[SuggestionItem]
