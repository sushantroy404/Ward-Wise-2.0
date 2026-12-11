"""Pydantic schemas for Explore and Discovery.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TrendingCommunityItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    category: str
    member_count: int
    posts_per_day: float
    trending_score: float
    location_label: str
    province: str
    avatar_url: str | None = None
    banner_url: str | None = None


class UpcomingEventItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    category: str
    starts_at: datetime
    date_iso: str
    start_time: str
    location: str
    venue: str
    location_label: str
    going_count: int
    capacity: int | None = None
    cover_image_url: str | None = None


class SuggestedCommunityItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    description: str
    category: str
    member_count: int
    location_label: str
    match_reason: str = "Recommended for you"


class GovernmentNoticeItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str | None = None
    content: str
    author_name: str
    location_label: str | None = None
    created_at: datetime
    media_url: str | None = None
    # P3 notice metadata enrichment
    reference_number: str | None = None
    priority: str | None = "normal"
    category: str | None = None
    expiry_date: str | None = None
    ward_number: int | None = None
    department: str | None = None


class ExploreResponse(BaseModel):
    trending_communities: list[TrendingCommunityItem]
    upcoming_events: list[UpcomingEventItem]
    suggested_communities: list[SuggestedCommunityItem]
    government_notices: list[GovernmentNoticeItem]
    last_updated: datetime
    etag: str
