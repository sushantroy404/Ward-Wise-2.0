from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user, get_db
from backend.app.core.rate_limit import rate_limit
from backend.app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    generate_reset_token,
    get_password_hash,
    hash_token,
)
from backend.app.models.auth import PasswordResetToken, RefreshToken
from backend.app.models.user import User
from backend.app.schemas.user import (
    LogoutRequest,
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshTokenRequest,
    Token,
    TokenPair,
    UserLogin,
    UserRegister,
    UserResponse,
)
from backend.app.services.user_service import user_service

router = APIRouter()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def _access_claims(user: User) -> dict:
    return {
        "role": user.role.value,
        "username": user.username,
        "tv": user.token_version,
    }


async def _issue_refresh_token(db: AsyncSession, user: User) -> str:
    refresh_token, jti, expires_at = create_refresh_token(subject=user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=jti,
            token_hash=hash_token(refresh_token),
            expires_at=expires_at,
        )
    )
    await db.commit()
    return refresh_token


async def _revoke_all_user_refresh_tokens(
    db: AsyncSession,
    user_id: str,
    now: datetime,
) -> None:
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit())],
)
async def register(user_in: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user and return access and refresh tokens."""
    user = await user_service.create_user(db, user_in)
    access_token = create_access_token(
        subject=user.id,
        additional_claims=_access_claims(user),
    )
    refresh_token = await _issue_refresh_token(db, user)
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=user,
    )


@router.post("/login", response_model=Token, dependencies=[Depends(rate_limit())])
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    """Authenticate user with email or username and password."""
    user = await user_service.authenticate(
        db, credentials.email_or_username, credentials.password
    )
    access_token = create_access_token(
        subject=user.id,
        additional_claims=_access_claims(user),
    )
    refresh_token = await _issue_refresh_token(db, user)
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=user,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get profile of current authenticated user."""
    return current_user


@router.post("/refresh", response_model=TokenPair, dependencies=[Depends(rate_limit())])
async def refresh_tokens(
    payload: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Rotate a valid refresh token; detect reuse and revoke the token family."""
    claims = decode_refresh_token(payload.refresh_token)
    if not claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    jti = str(claims["jti"])
    user_id = str(claims["sub"])

    result = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    stored = result.scalar_one_or_none()
    if stored is None or stored.token_hash != hash_token(payload.refresh_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    now = _utc_now()
    if stored.revoked_at is not None:
        await _revoke_all_user_refresh_tokens(db, stored.user_id, now)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    if _ensure_utc(stored.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user_res = await db.execute(select(User).where(User.id == user_id))
    user = user_res.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended",
        )

    access_token = create_access_token(
        subject=user.id,
        additional_claims=_access_claims(user),
    )
    new_refresh, new_jti, new_expires_at = create_refresh_token(subject=user.id)
    stored.revoked_at = now
    stored.replaced_by_jti = new_jti
    db.add(
        RefreshToken(
            user_id=user.id,
            jti=new_jti,
            token_hash=hash_token(new_refresh),
            expires_at=new_expires_at,
        )
    )
    await db.commit()

    return TokenPair(access_token=access_token, refresh_token=new_refresh)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    payload: LogoutRequest,
    db: AsyncSession = Depends(get_db),
):
    """Revoke the provided refresh token (idempotent)."""
    claims = decode_refresh_token(payload.refresh_token)
    if claims:
        jti = str(claims["jti"])
        result = await db.execute(select(RefreshToken).where(RefreshToken.jti == jti))
        stored = result.scalar_one_or_none()
        if (
            stored is not None
            and stored.revoked_at is None
            and stored.token_hash == hash_token(payload.refresh_token)
        ):
            stored.revoked_at = _utc_now()
            await db.commit()

    return MessageResponse(message="Logged out successfully")


@router.post(
    "/password-reset/request",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit())],
)
async def request_password_reset(
    payload: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
):
    """Issue a password reset token if an active account exists (generic 200)."""
    email_norm = payload.email.strip().lower()
    result = await db.execute(select(User).where(User.email == email_norm))
    user = result.scalar_one_or_none()
    if user is not None and user.is_active:
        raw_token = generate_reset_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=_utc_now() + timedelta(minutes=15),
            )
        )
        await db.commit()

    return MessageResponse(
        message="If an account with that email exists, a password reset link has been sent."
    )


@router.post(
    "/password-reset/confirm",
    response_model=MessageResponse,
    dependencies=[Depends(rate_limit())],
)
async def confirm_password_reset(
    payload: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db),
):
    """Verify reset token, update password, bump token_version, and revoke sessions."""
    now = _utc_now()
    result = await db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hash_token(payload.token)
        )
    )
    reset_record = result.scalar_one_or_none()
    if (
        reset_record is None
        or reset_record.used_at is not None
        or _ensure_utc(reset_record.expires_at) <= now
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    user_res = await db.execute(select(User).where(User.id == reset_record.user_id))
    user = user_res.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    user.hashed_password = get_password_hash(payload.new_password)
    user.token_version += 1
    reset_record.used_at = now
    await _revoke_all_user_refresh_tokens(db, user.id, now)
    await db.commit()

    return MessageResponse(message="Password has been reset successfully")
