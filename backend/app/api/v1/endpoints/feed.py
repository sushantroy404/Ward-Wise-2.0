from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user_optional, get_db
from backend.app.models.user import User
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.post import FeedFilterParams, PostResponse
from backend.app.services.feed_service import feed_service

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[PostResponse])
async def get_feed(
    scope: Optional[str] = Query(None, description="'all' | 'national' | 'ward' | 'community'"),
    ward_number: Optional[int] = Query(None, description="Filter by ward number"),
    municipality: Optional[str] = Query(None, description="Filter by municipality name"),
    community_id: Optional[str] = Query(None, description="Filter by community id"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve global or localized pulse feed with pagination."""
    filters = FeedFilterParams(
        scope=scope,
        ward_number=ward_number,
        municipality=municipality,
        community_id=community_id,
        page=page,
        page_size=page_size,
    )
    items, total = await feed_service.get_feed(db, current_user, filters)
    has_next = (page * page_size) < total

    return PaginatedResponse[PostResponse](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_next=has_next,
    )
