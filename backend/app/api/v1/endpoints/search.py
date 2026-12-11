"""API endpoints for search and instant discovery suggestions."""

from typing import Any, List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user_optional, get_db
from backend.app.schemas.common import ResponseEnvelope
from backend.app.modules.search.schemas import SearchResponse, SuggestionItem
from backend.app.modules.search.service import SearchService

router = APIRouter(tags=["search"])


@router.get("", response_model=SearchResponse)
async def search_all(
    q: str = Query(..., min_length=2, description="Search query string (min 2 chars)"),
    ward: Optional[int] = Query(None, description="Filter by ward number"),
    type: Optional[str] = Query(None, description="Optional entity type: community, event, user, post"),
    limit: int = Query(10, ge=1, le=50),
    viewer: Optional[Any] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
) -> SearchResponse:
    """Search across communities, events, users, and posts with visibility enforcement."""
    service = SearchService(db)
    return await service.search(query=q, viewer=viewer, ward_number=ward, entity_type=type, limit=limit)


@router.get("/suggest", response_model=List[SuggestionItem])
async def search_suggestions(
    q: str = Query(..., min_length=1, description="Prefix or keyword for suggestions"),
    limit: int = Query(5, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
) -> List[SuggestionItem]:
    """Fast prefix search suggestions for search typeaheads."""
    service = SearchService(db)
    return await service.get_suggestions(prefix=q, limit=limit)
