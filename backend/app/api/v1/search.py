"""FastAPI router for Unified Search and Autocomplete Suggestions.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.schemas.search import SearchResultsOut, SearchScope, SearchSuggestionOut
from app.services.p2_contracts import (
    AuthenticatedUser,
    PostServiceProtocol,
    get_db,
    get_optional_user,
    get_post_service,
)
from app.services.search import service as search_service

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("", response_model=SearchResultsOut)
def search(
    q: str = Query(default="", max_length=200),
    scope: SearchScope = Query(default="all"),
    category: str | None = Query(default=None),
    province: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> SearchResultsOut:
    return search_service.search_all(
        db,
        post_service,
        query=q,
        scope=scope,
        category=category,
        province=province,
        viewer_id=viewer.id if viewer else None,
        limit=limit,
    )


@router.get("/suggestions", response_model=list[SearchSuggestionOut])
def search_suggestions(
    q: str = Query(default="", max_length=100),
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db),
) -> list[SearchSuggestionOut]:
    return search_service.get_suggestions(db, query=q, limit=limit)
