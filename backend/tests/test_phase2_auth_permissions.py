from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from fastapi import APIRouter, Depends
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_active_user, require_permission
from backend.app.core.permissions import (
    has_permission,
    permission_registry,
    register_permission_provider,
)
from backend.app.core.rate_limit import rate_limiter
from backend.app.core.security import (
    create_access_token,
    create_refresh_token,
    generate_reset_token,
    hash_token,
)
from backend.app.main import app
from backend.app.models.auth import PasswordResetToken, RefreshToken
from backend.app.models.user import User, UserRole


@pytest.mark.asyncio
async def test_refresh_rotation_and_reuse_detection(
    client: AsyncClient,
    make_user,
    db_session: AsyncSession,
) -> None:
    user = await make_user(email="rotate@wardwise.np", password="Password123!")
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email_or_username": user.email, "password": "Password123!"},
    )
    assert login_resp.status_code == 200
    first_refresh = login_resp.json()["refresh_token"]
    assert first_refresh

    refreshed = await client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert refreshed.status_code == 200
    second_refresh = refreshed.json()["refresh_token"]
    assert second_refresh != first_refresh

    # Reusing the rotated token must fail and revoke the replacement token family.
    reuse = await client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert reuse.status_code == 401

    after_reuse = await client.post("/api/v1/auth/refresh", json={"refresh_token": second_refresh})
    assert after_reuse.status_code == 401

    revoked = (
        await db_session.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_not(None),
            )
        )
    ).scalars().all()
    assert len(revoked) == 2


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(client: AsyncClient, make_user) -> None:
    user = await make_user(email="logout@wardwise.np", password="Password123!")
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email_or_username": user.email, "password": "Password123!"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    out = await client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert out.status_code == 200

    reuse = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert reuse.status_code == 401


@pytest.mark.asyncio
async def test_password_reset_flow_and_token_invalidation(
    client: AsyncClient,
    make_user,
    auth_headers,
    db_session: AsyncSession,
) -> None:
    user = await make_user(email="reset@wardwise.np", password="OldPassword123!")
    old_headers = auth_headers(user)

    unknown = await client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "missing@wardwise.np"},
    )
    assert unknown.status_code == 200

    raw_token = generate_reset_token()
    db_session.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
        )
    )
    await db_session.commit()

    confirm = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "NewPassword123!"},
    )
    assert confirm.status_code == 200

    # Old access token invalidated via token_version bump
    assert (await client.get("/api/v1/auth/me", headers=old_headers)).status_code == 401

    # Old password fails, new password succeeds
    assert (
        await client.post(
            "/api/v1/auth/login",
            json={"email_or_username": user.email, "password": "OldPassword123!"},
        )
    ).status_code == 401
    assert (
        await client.post(
            "/api/v1/auth/login",
            json={"email_or_username": user.email, "password": "NewPassword123!"},
        )
    ).status_code == 200


@pytest.mark.asyncio
async def test_expired_and_refresh_token_rejected_on_protected_routes(
    client: AsyncClient,
    make_user,
) -> None:
    user = await make_user()
    expired = create_access_token(subject=user.id, expires_delta=timedelta(seconds=-5))
    assert (
        await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    ).status_code == 401

    refresh_tok, _, _ = create_refresh_token(subject=user.id)
    assert (
        await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {refresh_tok}"})
    ).status_code == 401


@pytest.mark.asyncio
async def test_suspended_user_and_status_role_idor_protection(
    client: AsyncClient,
    make_user,
    make_admin,
    make_role_user,
    auth_headers,
) -> None:
    citizen = await make_user()
    target = await make_user()
    admin = await make_admin()
    super_admin = await make_role_user(UserRole.SUPER_ADMIN)

    # Citizen cannot suspend or change roles (IDOR/privilege escalation blocked)
    assert (
        await client.patch(
            f"/api/v1/users/{target.id}/status",
            headers=auth_headers(citizen),
            json={"is_active": False},
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/api/v1/users/{target.id}/role",
            headers=auth_headers(citizen),
            json={"role": "super_admin"},
        )
    ).status_code == 403

    # Admin can suspend target; suspended target is blocked on /auth/me
    suspend = await client.patch(
        f"/api/v1/users/{target.id}/status",
        headers=auth_headers(admin),
        json={"is_active": False},
    )
    assert suspend.status_code == 200
    assert suspend.json()["is_active"] is False
    assert (await client.get("/api/v1/auth/me", headers=auth_headers(target))).status_code == 401

    # Super admin can update role
    role_resp = await client.patch(
        f"/api/v1/users/{target.id}/role",
        headers=auth_headers(super_admin),
        json={"role": "ward_official"},
    )
    assert role_resp.status_code == 200
    assert role_resp.json()["role"] == "ward_official"


@pytest.mark.asyncio
async def test_permissions_and_scoped_provider_registry(
    client: AsyncClient,
    make_user,
    make_role_user,
    auth_headers,
) -> None:
    citizen = await make_role_user(UserRole.CITIZEN)
    ward_official = await make_role_user(UserRole.WARD_OFFICIAL)
    super_admin = await make_role_user(UserRole.SUPER_ADMIN)

    assert has_permission(citizen, "posts:create") is True
    assert has_permission(citizen, "notices:publish") is False
    assert has_permission(ward_official, "notices:review") is True
    assert has_permission(super_admin, "any:custom:perm") is True

    @dataclass
    class FakeCommunity:
        id: str
        owner_id: str
        resource_type: str = "community"

    class FakeCommunityProvider:
        def has_permission(self, user: User, permission: str, resource: Any) -> bool:
            return isinstance(resource, FakeCommunity) and user.id == resource.owner_id

    owner = await make_user()
    outsider = await make_user()
    comm = FakeCommunity(id="c1", owner_id=owner.id)
    provider = FakeCommunityProvider()
    register_permission_provider("community", provider)
    try:
        assert has_permission(owner, "community:manage", resource=comm) is True
        assert has_permission(outsider, "community:manage", resource=comm) is False
    finally:
        permission_registry.unregister("community", provider)

    test_router = APIRouter(prefix="/_test_p2_rbac")

    @test_router.get("/active")
    async def _active(u: User = Depends(get_current_active_user)):
        return {"id": u.id}

    @test_router.get("/review", dependencies=[Depends(require_permission("notices:review"))])
    async def _review():
        return {"ok": True}

    app.include_router(test_router)
    try:
        assert (await client.get("/_test_p2_rbac/active", headers=auth_headers(citizen))).status_code == 200
        assert (await client.get("/_test_p2_rbac/review", headers=auth_headers(citizen))).status_code == 403
        assert (await client.get("/_test_p2_rbac/review", headers=auth_headers(ward_official))).status_code == 200
    finally:
        app.routes[:] = [r for r in app.routes if not getattr(r, "path", "").startswith("/_test_p2_rbac")]


@pytest.mark.asyncio
async def test_auth_rate_limiting(client: AsyncClient) -> None:
    rate_limiter.reset()
    for _ in range(10):
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email_or_username": "nobody@wardwise.np", "password": "wrong"},
        )
        assert resp.status_code == 401

    limited = await client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "nobody@wardwise.np", "password": "wrong"},
    )
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
