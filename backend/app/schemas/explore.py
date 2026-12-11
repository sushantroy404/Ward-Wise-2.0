"""Pydantic schemas for Explore feed and discovery."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from app.schemas.community import CommunityOut, CommunityPostOut
from app.schemas.event import WardEventOut


ExploreCategory = Literal[
    "all",
    "civic-roads",
    "local-economy",
    "education",
    "heritage-culture",
    "environment",
]


class TrendingDiscussionOut(BaseModel):
    id: str
    topic_label: str
    title: str
    meta: str
    category: str
    province: str
    target_to: str


class ExplorePersonOut(BaseModel):
    id: str
    name: str
    role_label: str
    location_label: str
    province: str
    category: str
    avatar_url: str | None = None
    is_online: bool = False
    is_following: bool = False
    profile_to: str


class ExplorePayloadOut(BaseModel):
    trending: list[TrendingDiscussionOut]
    posts: list[CommunityPostOut]
    communities: list[CommunityOut]
    upcoming_events: list[WardEventOut]
    people: list[ExplorePersonOut]
