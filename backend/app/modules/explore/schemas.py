"""Pydantic schemas for the Explore aggregated discovery endpoint."""

from typing import Any, Dict, List
from pydantic import BaseModel

from backend.app.modules.communities.schemas import CommunityResponse
from backend.app.modules.events.schemas import EventResponse
from backend.app.schemas.post import PostResponse


class ExploreResponse(BaseModel):
    """Aggregated discovery payload for the Explore tab."""

    trending_communities: List[CommunityResponse]
    upcoming_events: List[EventResponse]
    suggested_communities: List[CommunityResponse]
    government_notices: List[PostResponse]
    ranking_metadata: Dict[str, Any]
