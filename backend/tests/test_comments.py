import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_comments_lifecycle(client: AsyncClient, citizen_headers: dict, another_citizen_headers: dict):
    # 1. Create a post
    post_res = await client.post(
        "/api/v1/posts/",
        json={"content": "Community meeting this Friday at 5 PM."},
        headers=citizen_headers,
    )
    post_id = post_res.json()["id"]
    assert post_res.json()["commentCount"] == 0

    # 2. Add comment
    comment_payload = {"content": "I will attend and bring the neighborhood register."}
    comment_res = await client.post(
        f"/api/v1/posts/{post_id}/comments",
        json=comment_payload,
        headers=another_citizen_headers,
    )
    assert comment_res.status_code == 201
    comment_data = comment_res.json()
    assert comment_data["content"] == comment_payload["content"]
    assert comment_data["author"]["name"] == "Another Citizen"
    comment_id = comment_data["id"]

    # 3. Verify post comment_count incremented
    post_check = await client.get(f"/api/v1/posts/{post_id}")
    assert post_check.json()["commentCount"] == 1

    # 4. List comments
    list_res = await client.get(f"/api/v1/posts/{post_id}/comments")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1
    assert list_res.json()["items"][0]["id"] == comment_id

    # 5. Delete comment
    del_res = await client.delete(f"/api/v1/comments/{comment_id}", headers=another_citizen_headers)
    assert del_res.status_code == 200

    # 6. Verify post comment_count decremented
    post_after = await client.get(f"/api/v1/posts/{post_id}")
    assert post_after.json()["commentCount"] == 0
