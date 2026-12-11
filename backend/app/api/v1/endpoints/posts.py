from typing import Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user, get_current_user_optional, get_db
from backend.app.models.user import User
from backend.app.schemas.common import MessageResponse
from backend.app.schemas.post import PostCreate, PostResponse, PostUpdate
from backend.app.services.post_service import post_service

router = APIRouter()


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post_in: PostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new post."""
    post = await post_service.create_post(db, current_user, post_in)
    return await post_service.format_post(db, post, current_user=current_user)


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve a single post by ID."""
    post = await post_service.get_by_id(db, post_id)
    return await post_service.format_post(db, post, current_user=current_user)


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
    """Delete a post."""
    await post_service.delete_post(db, post_id, current_user)
    return MessageResponse(message="Post deleted successfully")
