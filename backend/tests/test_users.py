import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_user_profile_crud(client: AsyncClient, citizen_headers: dict):
    # 1. Get current user profile
    me_res = await client.get("/api/v1/users/me", headers=citizen_headers)
    assert me_res.status_code == 200
    user_data = me_res.json()
    user_id = user_data["id"]
    assert user_data["username"] == "test_citizen"

    # 2. Update current user bio and phone
    update_res = await client.patch(
        "/api/v1/users/me",
        json={"bio": "Active community organizer.", "phone_number": "+9779841000000"},
        headers=citizen_headers,
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["bio"] == "Active community organizer."
    assert updated["phone_number"] == "+9779841000000"

    # 3. Get public user summary
    summary_res = await client.get(f"/api/v1/users/{user_id}")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["id"] == user_id
    assert summary["name"] == "Test Citizen"
    assert summary["location"] == "Dhulikhel Ward 4"
