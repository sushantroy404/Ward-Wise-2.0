import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_and_read_post(client: AsyncClient, citizen_headers: dict):
    post_payload = {
        "content": "Water pipeline maintenance scheduled for Dhulikhel Ward 4 tomorrow morning.",
        "visibility": "public",
        "scope": "national",
        "location_label": "Dhulikhel Ward 4",
        "media": {
            "type": "image",
            "url": "https://example.com/water-pipe.jpg",
            "alt": "Water repair team",
            "headline": "Ward 4 Water Works",
        },
    }
    # 1. Create post
    create_res = await client.post("/api/v1/posts/", json=post_payload, headers=citizen_headers)
    assert create_res.status_code == 201
    post_data = create_res.json()
    assert post_data["content"] == post_payload["content"]
    assert post_data["locationLabel"] == "Dhulikhel Ward 4"
    assert post_data["likeCount"] == 0
    assert post_data["isLiked"] is False
    post_id = post_data["id"]

    # 2. Read post by ID
    get_res = await client.get(f"/api/v1/posts/{post_id}", headers=citizen_headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == post_id
    assert get_res.json()["author"]["name"] == "Test Citizen"


@pytest.mark.asyncio
async def test_update_and_delete_post(
    client: AsyncClient, citizen_headers: dict, another_citizen_headers: dict
):
    # 1. Create post by citizen
    post_payload = {"content": "Initial post content to be updated."}
    create_res = await client.post("/api/v1/posts/", json=post_payload, headers=citizen_headers)
    post_id = create_res.json()["id"]

    # 2. Another citizen tries to update -> 403 Forbidden
    unauthorized_update = await client.patch(
        f"/api/v1/posts/{post_id}",
        json={"content": "Malicious edit attempt"},
        headers=another_citizen_headers,
    )
    assert unauthorized_update.status_code == 403

    # 3. Owner updates successfully
    owner_update = await client.patch(
        f"/api/v1/posts/{post_id}",
        json={"content": "Updated post content by owner."},
        headers=citizen_headers,
    )
    assert owner_update.status_code == 200
    assert owner_update.json()["content"] == "Updated post content by owner."

    # 4. Owner deletes post
    del_res = await client.delete(f"/api/v1/posts/{post_id}", headers=citizen_headers)
    assert del_res.status_code == 200

    # 5. Verify post is gone -> 404
    get_res = await client.get(f"/api/v1/posts/{post_id}")
    assert get_res.status_code == 404
