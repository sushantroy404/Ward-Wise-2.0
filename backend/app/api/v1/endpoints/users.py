from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import (
    get_current_user,
    get_db,
    require_permission,
    require_role,
)
from backend.app.models.auth import RefreshToken
from backend.app.models.user import User, UserRole
from backend.app.schemas.user import (
    UserResponse,
    UserRoleUpdate,
    UserStatusUpdate,
    UserSummary,
    UserUpdate,
)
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


@router.patch(
    "/{user_id}/status",
    response_model=UserResponse,
    dependencies=[Depends(require_permission("users:moderate"))],
)
async def update_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Activate or suspend a user account (requires users:moderate)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.is_active = payload.is_active
    if not payload.is_active:
        user.token_version += 1
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )

    await db.commit()
    await db.refresh(user)
    return user


@router.patch(
    "/{user_id}/role",
    response_model=UserResponse,
    dependencies=[Depends(require_role(UserRole.SUPER_ADMIN))],
)
async def update_user_role(
    user_id: str,
    payload: UserRoleUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a user's platform role (requires super_admin)."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.role = payload.role
    user.token_version += 1
    await db.commit()
    await db.refresh(user)
    return user
