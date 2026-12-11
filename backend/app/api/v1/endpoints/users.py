from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.user import UserResponse, UserSummary, UserUpdate
from backend.app.services.user_service import user_service

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Retrieve current user profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_current_user_profile(
    user_in: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update profile details for current authenticated user."""
    return await user_service.update_user(db, current_user, user_in)


@router.get("/{user_id}", response_model=UserSummary)
async def get_user_by_id(user_id: str, db: AsyncSession = Depends(get_db)):
    """Retrieve public summary profile of a user."""
    user = await user_service.get_by_id(db, user_id)
    return UserSummary(
        id=user.id,
        name=user.full_name,
        username=user.username,
        avatar_url=user.avatar_url,
        role=user.role,
        ward_number=user.ward_number,
        municipality=user.municipality,
        location=f"{user.municipality} Ward {user.ward_number}" if user.ward_number else None,
        is_verified=user.is_verified,
    )
