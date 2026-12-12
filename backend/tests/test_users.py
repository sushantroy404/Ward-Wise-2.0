from fastapi.testclient import TestClient

from app.core.permissions import PlatformRole
from app.models.user import UserStatus


def test_get_and_update_me(client: TestClient, make_user, auth_headers) -> None:
    user = make_user(display_name="Before Name", ward="3", language_preference="en")
    headers = auth_headers(user)

    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["display_name"] == "Before Name"

    updated = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"display_name": "After Name", "ward": "7", "language_preference": "ne"},
    )
    assert updated.status_code == 200
    assert updated.json()["display_name"] == "After Name"
    assert updated.json()["ward"] == "7"
    assert updated.json()["language_preference"] == "ne"


def test_idor_attempts_on_user_endpoints_blocked(
    client: TestClient,
    make_user,
    auth_headers,
) -> None:
    alice = make_user(email="alice@wardwise.np")
    bob = make_user(email="bob@wardwise.np")
    alice_headers = auth_headers(alice)

    # Alice cannot read or modify Bob's user record
    assert client.get(f"/api/v1/users/{bob.id}", headers=alice_headers).status_code == 403
    assert (
        client.patch(
            f"/api/v1/users/{bob.id}",
            headers=alice_headers,
            json={"display_name": "Hacked"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/users/{bob.id}/status",
            headers=alice_headers,
            json={"status": "suspended"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/users/{bob.id}/role",
            headers=alice_headers,
            json={"role": "admin"},
        ).status_code
        == 403
    )


def test_admin_and_super_admin_user_management(
    client: TestClient,
    make_user,
    make_admin,
    make_role_user,
    auth_headers,
) -> None:
    target = make_user(email="target@wardwise.np")
    admin = make_admin()
    super_admin = make_role_user(PlatformRole.SUPER_ADMIN)

    # Admin can read and suspend target, but cannot promote to super_admin/admin role
    assert client.get(f"/api/v1/users/{target.id}", headers=auth_headers(admin)).status_code == 200
    suspend_resp = client.patch(
        f"/api/v1/users/{target.id}/status",
        headers=auth_headers(admin),
        json={"status": UserStatus.SUSPENDED},
    )
    assert suspend_resp.status_code == 200
    assert suspend_resp.json()["status"] == UserStatus.SUSPENDED

    assert (
        client.patch(
            f"/api/v1/users/{target.id}/role",
            headers=auth_headers(admin),
            json={"role": "moderator"},
        ).status_code
        == 403
    )

    role_resp = client.patch(
        f"/api/v1/users/{target.id}/role",
        headers=auth_headers(super_admin),
        json={"role": "notice_editor"},
    )
    assert role_resp.status_code == 200
    assert role_resp.json()["role"] == "notice_editor"
