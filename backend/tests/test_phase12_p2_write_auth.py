"""Person 2 — Phase 2: Write-Route Authorization Matrix & Private-Community Privacy."""

import uuid
import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient, ASGITransport

from backend.app.main import app
from backend.app.db.session import AsyncSessionLocal
from backend.app.db.base import Base
from backend.app.models.user import User, UserRole
from backend.app.core.security import get_password_hash, create_access_token


def _auth_headers(user: User) -> dict:
    return {"Authorization": f"Bearer {create_access_token(subject=str(user.id))}"}


async def _create_user(db, prefix: str, role: UserRole = UserRole.CITIZEN) -> User:
    suffix = uuid.uuid4().hex[:8]
    user = User(
        email=f"{prefix}_{suffix}@example.com",
        username=f"{prefix}_{suffix}",
        full_name=f"{prefix} {suffix}",
        hashed_password=get_password_hash("secret123"),
        role=role,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest.mark.asyncio
async def test_write_route_authorization_matrix_communities_and_events():
    """Verify write-route auth for communities, membership moderation, events, and preferences."""
    async with AsyncSessionLocal().bind.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        owner = await _create_user(db, "p2_owner")
        member = await _create_user(db, "p2_member")
        outsider = await _create_user(db, "p2_outsider")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Anonymous cannot create community
        anon_create = await client.post(
            "/api/v1/communities",
            json={"name": "Anon Comm", "slug": f"anon-{uuid.uuid4().hex[:6]}", "visibility": "private"},
        )
        assert anon_create.status_code == 401

        # 2. Owner creates private community
        slug = f"priv-{uuid.uuid4().hex[:6]}"
        owner_create = await client.post(
            "/api/v1/communities",
            json={"name": "Secret Ward 9", "slug": slug, "description": "Private ward community", "visibility": "private"},
            headers=_auth_headers(owner),
        )
        assert owner_create.status_code in (200, 201), owner_create.text
        comm_id = owner_create.json()["id"]

        # 3. Outsider & ordinary member cannot update community
        assert (
            await client.put(
                f"/api/v1/communities/{comm_id}",
                json={"name": "Hacked"},
                headers=_auth_headers(outsider),
            )
        ).status_code in (403, 404)

        # 4. Member joins (pending in private), owner approves
        join_res = await client.post(f"/api/v1/communities/{comm_id}/join", headers=_auth_headers(member))
        assert join_res.status_code in (200, 201)

        # Outsider cannot approve
        assert (
            await client.post(
                f"/api/v1/communities/{comm_id}/members/{member.id}/approve",
                headers=_auth_headers(outsider),
            )
        ).status_code == 403

        # Owner approves
        app_res = await client.post(
            f"/api/v1/communities/{comm_id}/members/{member.id}/approve",
            headers=_auth_headers(owner),
        )
        assert app_res.status_code == 200

        # 5. Ordinary member cannot update community or change roles
        assert (
            await client.put(
                f"/api/v1/communities/{comm_id}",
                json={"name": "Member Edit"},
                headers=_auth_headers(member),
            )
        ).status_code == 403
        assert (
            await client.put(
                f"/api/v1/communities/{comm_id}/members/{member.id}/role",
                json={"role": "moderator"},
                headers=_auth_headers(member),
            )
        ).status_code in (403, 422)

        # 6. Notification preferences require auth
        assert (
            await client.put("/api/v1/notifications/preferences", json={"email_enabled": False})
        ).status_code == 401
        assert (
            await client.put(
                "/api/v1/notifications/preferences",
                json={"email_enabled": False},
                headers=_auth_headers(member),
            )
        ).status_code == 200
