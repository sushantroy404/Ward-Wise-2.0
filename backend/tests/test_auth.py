import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "WardWise 2.0" in data["app"]


@pytest.mark.asyncio
async def test_register_and_login_flow(client: AsyncClient):
    register_payload = {
        "email": "sarita@wardwise.np",
        "username": "sarita_thapa",
        "password": "SecurePassword123!",
        "full_name": "Sarita Thapa",
        "ward_number": 3,
        "municipality": "Dhulikhel",
    }
    # 1. Register
    reg_res = await client.post("/api/v1/auth/register", json=register_payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert "access_token" in reg_data
    assert reg_data["user"]["email"] == "sarita@wardwise.np"
    assert reg_data["user"]["role"] == "citizen"

    # 2. Duplicate registration conflict
    dup_res = await client.post("/api/v1/auth/register", json=register_payload)
    assert dup_res.status_code == 409
    assert "already exists" in dup_res.json()["detail"]

    # 3. Login with email
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "sarita@wardwise.np", "password": "SecurePassword123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # 4. Access /auth/me
    headers = {"Authorization": f"Bearer {token}"}
    me_res = await client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["username"] == "sarita_thapa"
    assert me_data["full_name"] == "Sarita Thapa"


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    res = await client.post(
        "/api/v1/auth/login",
        json={"email_or_username": "non_existent_user", "password": "WrongPassword!"},
    )
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_auth_me_without_token(client: AsyncClient):
    res = await client.get("/api/v1/auth/me")
    assert res.status_code == 401
