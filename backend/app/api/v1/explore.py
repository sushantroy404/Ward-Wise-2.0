"""FastAPI router for Explore discovery.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.schemas.explore import ExplorePayloadOut
from app.services.explore import service as explore_service
from app.services.p2_contracts import (
    AuthenticatedUser,
    PostServiceProtocol,
    get_db,
    get_optional_user,
    get_post_service,
)

router = APIRouter(prefix="/explore", tags=["Explore"])


@router.get("", response_model=ExplorePayloadOut)
def get_explore(
    category: str = Query(default="all"),
    province: str | None = Query(default=None),
    limit: int = Query(default=12, ge=1, le=50),
    db: Session = Depends(get_db),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> ExplorePayloadOut:
    return explore_service.get_explore_payload(
        db,
        post_service,
        viewer_id=viewer.id if viewer else None,
        category=category,
        province=province,
        limit=limit,
    )
