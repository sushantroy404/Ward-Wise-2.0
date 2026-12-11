from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.dependencies import get_current_user, get_db
from backend.app.core.security import create_access_token
from backend.app.models.user import User
from backend.app.schemas.user import Token, UserLogin, UserRegister, UserResponse
from backend.app.services.user_service import user_service

router = APIRouter()


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user and return an access token."""
    user = await user_service.create_user(db, user_in)
    access_token = create_access_token(
        subject=user.id,
        additional_claims={"role": user.role.value, "username": user.username},
    )
    return Token(access_token=access_token, token_type="bearer", user=user)


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    """Authenticate user with email or username and password."""
    user = await user_service.authenticate(
        db, credentials.email_or_username, credentials.password
    )
    access_token = create_access_token(
        subject=user.id,
        additional_claims={"role": user.role.value, "username": user.username},
    )
    return Token(access_token=access_token, token_type="bearer", user=user)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get profile of current authenticated user."""
    return current_user
