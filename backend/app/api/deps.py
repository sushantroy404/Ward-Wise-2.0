import uuid
from collections.abc import Callable
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.permissions import PlatformRole, has_permission
from app.core.security import TokenValidationError, decode_token
from app.db.session import get_db
from app.models.user import User, UserStatus

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate the caller via Bearer JWT and return the User row."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_token(credentials.credentials, expected_type="access")
        user_id = uuid.UUID(str(payload["sub"]))
        token_version = int(payload.get("tv", -1))
    except (TokenValidationError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.get(User, user_id)
    if user is None or user.token_version != token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the authenticated user is active (not suspended)."""
    if current_user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended",
        )
    return current_user


def require_permission(
    permission: str,
    resource_loader: Callable[..., Any] | None = None,
) -> Callable[..., User]:
    """Dependency factory enforcing `has_permission(user, permission, resource)`."""

    if resource_loader is None:

        def _dependency(
            current_user: User = Depends(get_current_active_user),
        ) -> User:
            if not has_permission(current_user, permission):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Insufficient permissions",
                )
            return current_user

        return _dependency

    def _scoped_dependency(
        current_user: User = Depends(get_current_active_user),
        resource: Any = Depends(resource_loader),
    ) -> User:
        if not has_permission(current_user, permission, resource=resource):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return _scoped_dependency


def require_role(
    *roles: str | PlatformRole,
    allow_super_admin: bool = True,
) -> Callable[..., User]:
    """Dependency factory enforcing that the active user holds one of `roles`."""
    allowed = {role.value if isinstance(role, PlatformRole) else str(role) for role in roles}
    if allow_super_admin:
        allowed.add(PlatformRole.SUPER_ADMIN.value)

    def _dependency(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role",
            )
        return current_user

    return _dependency
