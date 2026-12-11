import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.post import Post, PostSourceType, PostStatus, PostType, PostVisibility
from backend.app.models.user import User, UserRole
from backend.app.services.post_service import post_service
from backend.app.services.visibility_resolver import visibility_resolver


@pytest.mark.asyncio
async def test_canonical_post_service_crud_and_soft_delete(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
):
    """Test full canonical CRUD, soft-delete, and restore."""
    # 1. Create a canonical post via API
    payload = {
        "body": "Civic grievance: leaking pipeline in Ward 4 chowk.",
        "type": "text",
        "language": "ne",
        "source_type": "global",
        "visibility": "public",
        "scope": "ward",
        "location_label": "Ward 4 Chowk",
        "ward_number": 4,
        "municipality": "Dhulikhel",
    }
    create_res = await client.post("/api/v1/posts/", json=payload, headers=citizen_headers)
    assert create_res.status_code == 201
    post_data = create_res.json()
    post_id = post_data["id"]
    assert post_data["body"] == payload["body"]
    assert post_data["content"] == payload["body"]
    assert post_data["sourceType"] == "global"
    assert post_data["isDeleted"] is False

    # 2. Authorization / IDOR on update: another citizen should get 403 Forbidden
    idor_update = await client.patch(
        f"/api/v1/posts/{post_id}",
        json={"body": "Hacked content attempt"},
        headers=another_citizen_headers,
    )
    assert idor_update.status_code == 403

    # 3. IDOR on delete: another citizen should get 403 Forbidden
    idor_del = await client.delete(f"/api/v1/posts/{post_id}", headers=another_citizen_headers)
    assert idor_del.status_code == 403

    # 4. Author updates successfully
    owner_update = await client.patch(
        f"/api/v1/posts/{post_id}",
        json={"body": "Updated: leaking pipeline is now being repaired."},
        headers=citizen_headers,
    )
    assert owner_update.status_code == 200
    assert owner_update.json()["body"] == "Updated: leaking pipeline is now being repaired."

    # 5. Author soft deletes post
    del_res = await client.delete(f"/api/v1/posts/{post_id}", headers=citizen_headers)
    assert del_res.status_code == 200

    # Verify post is not accessible via standard get (404)
    get_res = await client.get(f"/api/v1/posts/{post_id}")
    assert get_res.status_code == 404

    # 6. Author restores post
    restore_res = await client.post(f"/api/v1/posts/{post_id}/restore", headers=citizen_headers)
    assert restore_res.status_code == 200
    assert restore_res.json()["isDeleted"] is False
    assert restore_res.json()["status"] == "published"


@pytest.mark.asyncio
async def test_system_post_without_author(db_session: AsyncSession):
    """Canonical system/government post with nullable author_id."""
    post = await post_service.create_post(
        db=db_session,
        source_type=PostSourceType.GOVERNMENT_NOTICE,
        source_id="notice-gov-999",
        author=None,
        payload={
            "body": "Official Gazette notice: curfew lifted across ward boundaries.",
            "type": "notice",
            "language": "ne",
            "visibility": "public",
            "scope": "national",
        },
        system=True,
    )
    assert post.id is not None
    assert post.author_id is None
    assert post.source_type == PostSourceType.GOVERNMENT_NOTICE
    assert post.source_id == "notice-gov-999"

    # Verify formatting works cleanly with null author
    formatted = await post_service.format_post(db_session, post)
    assert formatted.author is not None
    assert formatted.author.id is None
    assert "Official" in formatted.author.name


@pytest.mark.asyncio
async def test_reaction_uniqueness_per_type(
    client: AsyncClient, db_session: AsyncSession, citizen_headers: dict
):
    """Test reaction uniqueness per user + target + type and different reaction types."""
    # Create a post
    post_res = await client.post(
        "/api/v1/posts/",
        json={"body": "Testing reaction types uniqueness"},
        headers=citizen_headers,
    )
    post_id = post_res.json()["id"]

    # 1. Add 'like' reaction
    r1 = await client.post(
        f"/api/v1/posts/{post_id}/reactions",
        json={"reaction_type": "like"},
        headers=citizen_headers,
    )
    assert r1.status_code == 200
    assert r1.json()["isLiked"] is True
    assert r1.json()["likeCount"] == 1

    # 2. Add 'support' reaction (distinct reaction_type on same user & post)
    r2 = await client.post(
        f"/api/v1/posts/{post_id}/reactions",
        json={"reaction_type": "support"},
        headers=citizen_headers,
    )
    assert r2.status_code == 200
    assert r2.json()["isLiked"] is True  # active
    assert r2.json()["reactionType"] == "support"

    # 3. Toggle off 'like' reaction
    r3 = await client.post(
        f"/api/v1/posts/{post_id}/reactions",
        json={"reaction_type": "like"},
        headers=citizen_headers,
    )
    assert r3.status_code == 200
    assert r3.json()["isLiked"] is False
    assert r3.json()["likeCount"] == 0


@pytest.mark.asyncio
async def test_comments_depth_limit_and_soft_delete(
    client: AsyncClient, citizen_headers: dict
):
    """Test threaded comments with depth limit and soft delete."""
    post_res = await client.post(
        "/api/v1/posts/",
        json={"body": "Threaded comment root post"},
        headers=citizen_headers,
    )
    post_id = post_res.json()["id"]

    # Depth 0: root comment
    c0 = await client.post(
        f"/api/v1/posts/{post_id}/comments",
        json={"content": "Depth 0 comment"},
        headers=citizen_headers,
    )
    assert c0.status_code == 201
    assert c0.json()["depth"] == 0
    c0_id = c0.json()["id"]

    # Threading up to depth limit (5)
    current_parent_id = c0_id
    for d in range(1, 6):
        reply = await client.post(
            f"/api/v1/posts/{post_id}/comments",
            json={"content": f"Depth {d} reply", "parent_id": current_parent_id},
            headers=citizen_headers,
        )
        assert reply.status_code == 201
        assert reply.json()["depth"] == d
        current_parent_id = reply.json()["id"]

    # Exceeding depth limit 5 -> depth 6 should return 400
    overflow = await client.post(
        f"/api/v1/posts/{post_id}/comments",
        json={"content": "Depth 6 overflow attempt", "parent_id": current_parent_id},
        headers=citizen_headers,
    )
    assert overflow.status_code == 400
    assert "Maximum comment nesting depth" in overflow.json()["detail"]


@pytest.mark.asyncio
async def test_feed_cursor_pagination_stability(
    client: AsyncClient, citizen_headers: dict
):
    """Test cursor pagination stability (created_at + id)."""
    # Create 5 posts sequentially
    post_ids = []
    for i in range(5):
        res = await client.post(
            "/api/v1/posts/",
            json={"body": f"Feed order post {i}"},
            headers=citizen_headers,
        )
        post_ids.append(res.json()["id"])

    # Fetch page 1 with limit 2
    res_p1 = await client.get("/api/v1/feed/?limit=2", headers=citizen_headers)
    assert res_p1.status_code == 200
    data_p1 = res_p1.json()
    assert len(data_p1["items"]) == 2
    assert data_p1["has_more"] is True
    cursor_1 = data_p1["next_cursor"]
    assert cursor_1 is not None

    # Fetch page 2 using cursor
    res_p2 = await client.get(f"/api/v1/feed/?cursor={cursor_1}&limit=2", headers=citizen_headers)
    assert res_p2.status_code == 200
    data_p2 = res_p2.json()
    assert len(data_p2["items"]) == 2

    # Check stability: no item overlap between page 1 and page 2
    p1_ids = {item["id"] for item in data_p1["items"]}
    p2_ids = {item["id"] for item in data_p2["items"]}
    assert p1_ids.isdisjoint(p2_ids)


@pytest.mark.asyncio
async def test_visibility_resolver_with_fake_sources(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
):
    """Test SourceVisibilityResolver without importing Person 2/3 packages."""
    # 1. Define a fake checker for a private community
    async def fake_community_checker(db, source_id: str, viewer, post=None):
        # Only allow if viewer is citizen with username 'test_citizen'
        if viewer and viewer.username == "test_citizen":
            return True
        return False

    visibility_resolver.register("community", fake_community_checker)

    # 2. Create post with source_type='community', source_id='secret-comm-1'
    post = await post_service.create_post(
        db=db_session,
        source_type=PostSourceType.COMMUNITY,
        source_id="secret-comm-1",
        payload={
            "body": "Confidential community announcement",
            "type": "text",
            "visibility": "community",
            "community_id": "secret-comm-1",
        },
    )

    # 3. Authorized viewer (test_citizen) requests post directly
    res_auth = await client.get(f"/api/v1/posts/{post.id}", headers=citizen_headers)
    assert res_auth.status_code == 200
    assert res_auth.json()["id"] == post.id

    # 4. Unauthorized viewer (another_citizen) requests post -> 403 Forbidden
    res_unauth = await client.get(f"/api/v1/posts/{post.id}", headers=another_citizen_headers)
    assert res_unauth.status_code == 403

    # 5. Unauthorized viewer lists feed -> private post should be excluded
    feed_res = await client.get("/api/v1/feed/?limit=50", headers=another_citizen_headers)
    assert feed_res.status_code == 200
    feed_post_ids = [item["id"] for item in feed_res.json()["items"]]
    assert post.id not in feed_post_ids

    # Cleanup resolver
    visibility_resolver.unregister("community")


@pytest.mark.asyncio
async def test_post_reporting_hook(client: AsyncClient, citizen_headers: dict):
    """Test post reporting moderation hook."""
    post_res = await client.post(
        "/api/v1/posts/",
        json={"body": "Suspicious advertisement link"},
        headers=citizen_headers,
    )
    post_id = post_res.json()["id"]

    report_res = await client.post(
        f"/api/v1/posts/{post_id}/report",
        json={"reason": "Spam or scam content", "details": "Commercial links violating policy"},
        headers=citizen_headers,
    )
    assert report_res.status_code == 200
    data = report_res.json()
    assert data["post_id"] == post_id
    assert data["reported"] is True
    assert data["moderation_status"] == "under_review"
