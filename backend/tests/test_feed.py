import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_feed_pagination_and_filtering(client: AsyncClient, citizen_headers: dict):
    # Create 3 posts: 2 national, 1 ward-specific
    await client.post(
        "/api/v1/posts/",
        json={"content": "National news post 1", "scope": "national"},
        headers=citizen_headers,
    )
    await client.post(
        "/api/v1/posts/",
        json={"content": "National news post 2", "scope": "national"},
        headers=citizen_headers,
    )
    await client.post(
        "/api/v1/posts/",
        json={
            "content": "Ward 4 local notice",
            "scope": "ward",
            "ward_number": 4,
            "municipality": "Dhulikhel",
        },
        headers=citizen_headers,
    )

    # 1. Fetch general feed
    feed_res = await client.get("/api/v1/feed/?page=1&page_size=10", headers=citizen_headers)
    assert feed_res.status_code == 200
    feed_data = feed_res.json()
    assert "items" in feed_data
    assert feed_data["total"] >= 3

    # 2. Filter by national scope
    national_res = await client.get("/api/v1/feed/?scope=national", headers=citizen_headers)
    assert national_res.status_code == 200
    for item in national_res.json()["items"]:
        assert item["scope"] == "national"

    # 3. Filter by ward scope
    ward_res = await client.get(
        "/api/v1/feed/?scope=ward&ward_number=4&municipality=Dhulikhel",
        headers=citizen_headers,
    )
    assert ward_res.status_code == 200
    for item in ward_res.json()["items"]:
        assert item["wardNumber"] == 4
