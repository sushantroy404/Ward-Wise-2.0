from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    generate_reset_token,
    hash_token,
)
from app.db.base import utc_now
from app.models.auth import PasswordResetToken, RefreshToken
from app.models.user import UserStatus


def test_signup_and_duplicate_generic_error(client: TestClient) -> None:
    payload = {
        "email": "citizen@wardwise.np",
        "password": "Password123!",
        "display_name": "Sita Sharma",
        "phone": "+9779800000001",
        "ward": "5",
        "municipality": "Kathmandu",
        "language_preference": "ne",
    }
    resp = client.post("/api/v1/auth/signup", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["email"] == "citizen@wardwise.np"
    assert data["user"]["role"] == "user"
    assert data["user"]["language_preference"] == "ne"
    assert data["access_token"]
    assert data["refresh_token"]

    dup = client.post("/api/v1/auth/signup", json=payload)
    assert dup.status_code == 400
    assert "Unable to register" in dup.json()["detail"]


def test_login_success_and_generic_failures(client: TestClient, make_user) -> None:
    make_user(email="ram@wardwise.np", password="CorrectPassword1!")

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "ram@wardwise.np", "password": "CorrectPassword1!"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]
    assert ok.json()["refresh_token"]

    wrong_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "ram@wardwise.np", "password": "WrongPassword!"},
    )
    unknown_email = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@wardwise.np", "password": "WrongPassword!"},
    )
    assert wrong_pw.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_pw.json()["detail"] == unknown_email.json()["detail"] == "Invalid credentials"


def test_refresh_rotation_and_reuse_detection(
    client: TestClient,
    make_user,
    db_session: Session,
) -> None:
    make_user(email="rotate@wardwise.np", password="Password123!")
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "rotate@wardwise.np", "password": "Password123!"},
    )
    first_refresh = login_resp.json()["refresh_token"]

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert refreshed.status_code == 200
    second_refresh = refreshed.json()["refresh_token"]
    assert second_refresh != first_refresh

    # Reusing the rotated token must fail AND revoke the replacement token family.
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert reuse.status_code == 401

    after_reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": second_refresh})
    assert after_reuse.status_code == 401

    revoked_count = db_session.scalars(
        select(RefreshToken).where(RefreshToken.revoked_at.is_not(None))
    ).all()
    assert len(revoked_count) == 2


def test_logout_revokes_refresh_token(client: TestClient, make_user) -> None:
    make_user(email="logout@wardwise.np", password="Password123!")
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "logout@wardwise.np", "password": "Password123!"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    out = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert out.status_code == 200

    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert reuse.status_code == 401


def test_expired_invalid_and_wrong_type_tokens(client: TestClient, make_user) -> None:
    user = make_user(email="tok@wardwise.np")

    expired_access = create_access_token(
        subject=str(user.id),
        role=user.role,
        token_version=user.token_version,
        expires_delta=timedelta(seconds=-5),
    )
    r_exp = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {expired_access}"},
    )
    assert r_exp.status_code == 401

    r_bad = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer not-a-jwt"},
    )
    assert r_bad.status_code == 401

    refresh_tok, _, _ = create_refresh_token(subject=str(user.id))
    r_wrong_type = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {refresh_tok}"},
    )
    assert r_wrong_type.status_code == 401


def test_suspended_user_blocked_everywhere(
    client: TestClient,
    make_user,
    auth_headers,
) -> None:
    suspended = make_user(
        email="suspended@wardwise.np",
        password="Password123!",
        status=UserStatus.SUSPENDED,
    )

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "suspended@wardwise.np", "password": "Password123!"},
    )
    assert login_resp.status_code == 403

    me_resp = client.get("/api/v1/users/me", headers=auth_headers(suspended))
    assert me_resp.status_code == 403


def test_password_reset_flow_and_token_invalidation(
    client: TestClient,
    make_user,
    auth_headers,
    db_session: Session,
) -> None:
    user = make_user(email="reset@wardwise.np", password="OldPassword123!")
    old_headers = auth_headers(user)

    # Generic 200 even for unknown email
    unknown_req = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "missing@wardwise.np"},
    )
    assert unknown_req.status_code == 200

    raw_token = generate_reset_token()
    db_session.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=utc_now() + timedelta(minutes=15),
        )
    )
    db_session.commit()

    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "NewPassword123!"},
    )
    assert confirm.status_code == 200

    # Old access token invalidated via token_version bump
    assert client.get("/api/v1/users/me", headers=old_headers).status_code == 401

    # Old password fails, new password succeeds
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "reset@wardwise.np", "password": "OldPassword123!"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "reset@wardwise.np", "password": "NewPassword123!"},
        ).status_code
        == 200
    )


def test_auth_rate_limiting(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "AUTH_RATE_LIMIT_MAX_REQUESTS", 3)
    for _ in range(3):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "x@wardwise.np", "password": "wrong"},
        )
        assert resp.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        json={"email": "x@wardwise.np", "password": "wrong"},
    )
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
