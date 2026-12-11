"""Pydantic schemas for Unified Search and Autocomplete Suggestions."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from app.schemas.community import CommunityOut, CommunityPostOut
from app.schemas.event import WardEventOut


SearchScope = Literal["all", "communities", "events", "posts"]


class SearchSuggestionOut(BaseModel):
    id: str
    kind: Literal["community", "event", "topic"]
    label: str
    subtitle: str
    target_to: str


class SearchResultsOut(BaseModel):
    query: str
    scope: SearchScope
    communities: list[CommunityOut]
    events: list[WardEventOut]
    posts: list[CommunityPostOut]
    total_count: int
