from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user, get_current_user_optional, get_db
from backend.app.models.user import User
from backend.app.schemas.common import MessageResponse, ResponseEnvelope
from backend.app.schemas.post import PostCreate, PostResponse, PostUpdate
from backend.app.schemas.reaction import ReactionCreate, ReactionToggleResponse, SavedPostToggleResponse
from backend.app.schemas.report import ReportPostRequest, ReportPostResponse
from backend.app.services.post_service import post_service

router = APIRouter()


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post_in: PostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new post."""
    post = await post_service.create_post(
        db=db,
        source_type=post_in.source_type,
        source_id=post_in.source_id or post_in.community_id,
        author=current_user,
        payload=post_in,
        system=False,
    )
    return await post_service.format_post(db, post, current_user=current_user)


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve a single post by ID."""
    return await post_service.get_post(db, post_id, viewer=current_user)


@router.patch("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: str,
    post_in: PostUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update post content or visibility."""
    post = await post_service.update_post(db, post_id, current_user, post_in)
    return await post_service.format_post(db, post, current_user=current_user)


@router.delete("/{post_id}", response_model=MessageResponse)
async def delete_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Soft delete a post."""
    await post_service.delete_post(db, post_id, current_user)
    return MessageResponse(message="Post deleted successfully")


@router.post("/{post_id}/restore", response_model=PostResponse)
async def restore_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Restore a soft-deleted post."""
    post = await post_service.restore_post(db, post_id, current_user)
    return await post_service.format_post(db, post, current_user=current_user)


@router.post("/{post_id}/reactions", response_model=ReactionToggleResponse)
async def toggle_post_reaction(
    post_id: str,
    reaction_in: Optional[ReactionCreate] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """React or toggle reaction on a post."""
    rtype = reaction_in.reaction_type if reaction_in else "like"
    is_active, count = await post_service.react(db, post_id, current_user, reaction_type=rtype)
    return ReactionToggleResponse(isLiked=is_active, likeCount=count, reactionType=rtype)


@router.post("/{post_id}/save", response_model=SavedPostToggleResponse)
async def toggle_post_save(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Save or bookmark a post."""
    is_saved = await post_service.save(db, post_id, current_user)
    return SavedPostToggleResponse(isSaved=is_saved)


@router.post("/{post_id}/report", response_model=ReportPostResponse)
async def report_post(
    post_id: str,
    report_in: ReportPostRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Report post for moderation."""
    res = await post_service.report_post(
        db=db,
        post_id=post_id,
        user=current_user,
        reason=report_in.reason,
        details=report_in.details,
    )
    return ReportPostResponse(**res)
