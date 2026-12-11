"""FastAPI REST router for Explore & Discovery.

Owned by Person 2 (Communities & Engagement).
Export name: `router` (unregistered in central router until Person 1 lands routing).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.modules.explore.schemas import ExploreResponse
from app.modules.explore.service import ExploreService
from app.services.p2_contracts import (
    AuthenticatedUser,
    NoticeReadServiceProtocol,
    PostServiceProtocol,
    get_db,
    get_notice_read_service,
    get_optional_user,
    get_post_service,
)

router = APIRouter(prefix="/explore", tags=["explore"])


def get_db_session() -> Any:
    # TODO(contract: db_session v1): Wire to Person 1 get_db dependency
    return get_db()


@router.get("", response_model=ExploreResponse)
def get_explore_feed_endpoint(
    response: Response,
    category: str | None = Query(default=None, description="Optional domain or category filter"),
    province: str | None = Query(default=None, description="Optional province filter"),
    limit: int = Query(default=10, ge=1, le=50, description="Items per section limit"),
    db: Session = Depends(get_db_session),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
    notice_read_service: NoticeReadServiceProtocol = Depends(get_notice_read_service),
) -> ExploreResponse:
    """Aggregated Explore discovery feed featuring trending communities, upcoming events,

    ward-tailored suggestions, and official government notices.
    """
    service = ExploreService(
        db,
        post_service=post_service,
        notice_read_service=notice_read_service,
    )
    payload = service.get_explore_feed(
        viewer=viewer,
        category=category,
        province=province,
        limit=limit,
    )

    # Set cache-friendly HTTP headers
    response.headers["Cache-Control"] = "public, max-age=60"
    response.headers["ETag"] = payload.etag

    return payload
