from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.reaction import ReactionCreate, ReactionToggleResponse
from backend.app.services.reaction_service import reaction_service

router = APIRouter()


@router.post("/posts/{post_id}/reactions", response_model=ReactionToggleResponse)
async def toggle_post_reaction(
    post_id: str,
    reaction_in: Optional[ReactionCreate] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Toggle a reaction (e.g. like) on a post."""
    rtype = reaction_in.reaction_type if reaction_in else "like"
    is_liked, like_count = await reaction_service.toggle_post_like(
        db, post_id, current_user, reaction_type=rtype
    )
    return ReactionToggleResponse(isLiked=is_liked, likeCount=like_count, reactionType=rtype)


@router.post("/comments/{comment_id}/reactions", response_model=ReactionToggleResponse)
async def toggle_comment_reaction(
    comment_id: str,
    reaction_in: Optional[ReactionCreate] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Toggle a reaction on a comment."""
    rtype = reaction_in.reaction_type if reaction_in else "like"
    is_active, count = await reaction_service.toggle_comment_reaction(
        db, comment_id, current_user, reaction_type=rtype
    )
    return ReactionToggleResponse(isLiked=is_active, likeCount=count, reactionType=rtype)
