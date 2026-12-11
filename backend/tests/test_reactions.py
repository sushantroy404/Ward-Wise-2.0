import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_reaction_and_saved_posts_flow(client: AsyncClient, citizen_headers: dict):
    # 1. Create post
    post_res = await client.post(
        "/api/v1/posts/",
        json={"content": "Solar street lamp installation complete in Chowk 2."},
        headers=citizen_headers,
    )
    post_id = post_res.json()["id"]

    # 2. Toggle like on
    like1_res = await client.post(f"/api/v1/posts/{post_id}/reactions", headers=citizen_headers)
    assert like1_res.status_code == 200
    assert like1_res.json()["isLiked"] is True
    assert like1_res.json()["likeCount"] == 1

    # Verify on post query
    post_check1 = await client.get(f"/api/v1/posts/{post_id}", headers=citizen_headers)
    assert post_check1.json()["isLiked"] is True
    assert post_check1.json()["likeCount"] == 1

    # 3. Toggle like off
    like2_res = await client.post(f"/api/v1/posts/{post_id}/reactions", headers=citizen_headers)
    assert like2_res.status_code == 200
    assert like2_res.json()["isLiked"] is False
    assert like2_res.json()["likeCount"] == 0

    # 4. Save post
    save1_res = await client.post(f"/api/v1/posts/{post_id}/save", headers=citizen_headers)
    assert save1_res.status_code == 200
    assert save1_res.json()["isSaved"] is True

    # 5. Fetch saved posts list
    saved_list_res = await client.get("/api/v1/saved-posts/", headers=citizen_headers)
    assert saved_list_res.status_code == 200
    assert saved_list_res.json()["total"] == 1
    assert saved_list_res.json()["items"][0]["id"] == post_id
    assert saved_list_res.json()["items"][0]["isSaved"] is True

    # 6. Unsave post
    save2_res = await client.post(f"/api/v1/posts/{post_id}/save", headers=citizen_headers)
    assert save2_res.status_code == 200
    assert save2_res.json()["isSaved"] is False

    # 7. Saved posts list is now empty
    saved_empty_res = await client.get("/api/v1/saved-posts/", headers=citizen_headers)
    assert saved_empty_res.status_code == 200
    assert saved_empty_res.json()["total"] == 0
