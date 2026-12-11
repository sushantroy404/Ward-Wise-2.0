from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.post import PostResponse
from backend.app.services.reaction_service import reaction_service

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[PostResponse])
async def get_saved_posts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve saved/bookmarked posts for current authenticated user."""
    items, total = await reaction_service.get_saved_posts(db, current_user, page, page_size)
    has_next = (page * page_size) < total

    return PaginatedResponse[PostResponse](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_next=has_next,
    )
