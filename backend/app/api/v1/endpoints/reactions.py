from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.reaction import ReactionToggleResponse, SavedPostToggleResponse
from backend.app.services.reaction_service import reaction_service

router = APIRouter()


@router.post("/posts/{post_id}/reactions", response_model=ReactionToggleResponse)
async def toggle_post_like(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Toggle like on a post."""
    is_liked, like_count = await reaction_service.toggle_post_like(db, post_id, current_user)
    return ReactionToggleResponse(isLiked=is_liked, likeCount=like_count)


@router.post("/posts/{post_id}/save", response_model=SavedPostToggleResponse)
async def toggle_post_save(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Toggle save/bookmark status on a post."""
    is_saved = await reaction_service.toggle_save_post(db, post_id, current_user)
    return SavedPostToggleResponse(isSaved=is_saved)
