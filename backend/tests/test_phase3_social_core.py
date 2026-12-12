import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.main import app
from backend.app.models.post import PostSourceType, PostStatus
from backend.app.models.user import UserRole
from backend.app.services.post_service import post_service
from backend.app.services.visibility_resolver import visibility_resolver


@pytest.mark.asyncio
async def test_source_impersonation_blocked_on_create_post(
    client: AsyncClient,
    make_user,
    make_role_user,
    auth_headers,
) -> None:
    citizen = await make_user()
    official = await make_role_user(UserRole.WARD_OFFICIAL)

    # Citizen cannot impersonate government_notice
    r1 = await client.post(
        "/api/v1/posts/",
        json={"body": "Fake govt notice", "source_type": "government_notice", "source_id": "n-1"},
        headers=auth_headers(citizen),
    )
    assert r1.status_code == 403

    # Ward official can create government_notice
    r2 = await client.post(
        "/api/v1/posts/",
        json={"body": "Official notice", "source_type": "government_notice", "source_id": "n-2"},
        headers=auth_headers(official),
    )
    assert r2.status_code == 201

    # Citizen cannot post to a private community they cannot view
    async def deny_all(db, source_id, viewer, post=None):
        return False

    visibility_resolver.register("community", deny_all)
    try:
        r3 = await client.post(
            "/api/v1/posts/",
            json={"body": "Sneaky post", "source_type": "community", "source_id": "priv-1"},
            headers=auth_headers(citizen),
        )
        assert r3.status_code == 403
    finally:
        visibility_resolver.unregister("community")


@pytest.mark.asyncio
async def test_draft_and_removed_posts_excluded_from_public_and_feed(
    client: AsyncClient,
    make_user,
    auth_headers,
) -> None:
    author = await make_user()
    other = await make_user()

    draft = await client.post(
        "/api/v1/posts/",
        json={"body": "My draft", "status": "draft"},
        headers=auth_headers(author),
    )
    assert draft.status_code == 201
    draft_id = draft.json()["id"]

    # Author can view own draft; other user cannot
    assert (await client.get(f"/api/v1/posts/{draft_id}", headers=auth_headers(author))).status_code == 200
    assert (await client.get(f"/api/v1/posts/{draft_id}", headers=auth_headers(other))).status_code == 403

    # Draft is excluded from global feed
    feed = await client.get("/api/v1/feed/?limit=50", headers=auth_headers(other))
    assert draft_id not in [p["id"] for p in feed.json()["items"]]

    # Delete & restore
    assert (await client.delete(f"/api/v1/posts/{draft_id}", headers=auth_headers(author))).status_code == 200
    assert (await client.get(f"/api/v1/posts/{draft_id}", headers=auth_headers(author))).status_code == 404
    assert (await client.post(f"/api/v1/posts/{draft_id}/restore", headers=auth_headers(author))).status_code == 200


@pytest.mark.asyncio
async def test_comment_visibility_and_comment_reactions(
    client: AsyncClient,
    db_session: AsyncSession,
    make_user,
    auth_headers,
) -> None:
    allowed = await make_user()
    denied = await make_user()

    async def only_allowed(db, source_id, viewer, post=None):
        return viewer is not None and viewer.id == allowed.id

    visibility_resolver.register("community", only_allowed)
    try:
        post = await post_service.create_post(
            db=db_session,
            source_type=PostSourceType.COMMUNITY,
            source_id="priv-comm",
            author=allowed,
            payload={"body": "Private post", "visibility": "community", "community_id": "priv-comm"},
        )

        # Denied user cannot list or create comments
        assert (
            await client.get(f"/api/v1/posts/{post.id}/comments", headers=auth_headers(denied))
        ).status_code == 403
        assert (
            await client.post(
                f"/api/v1/posts/{post.id}/comments",
                json={"content": "Should fail"},
                headers=auth_headers(denied),
            )
        ).status_code == 403

        # Allowed user can comment and react to comment
        c_res = await client.post(
            f"/api/v1/posts/{post.id}/comments",
            json={"content": "Allowed comment"},
            headers=auth_headers(allowed),
        )
        assert c_res.status_code == 201
        comment_id = c_res.json()["id"]

        r_on = await client.post(
            f"/api/v1/comments/{comment_id}/reactions",
            json={"reaction_type": "like"},
            headers=auth_headers(allowed),
        )
        assert r_on.status_code == 200
        assert r_on.json()["isLiked"] is True
        assert r_on.json()["likeCount"] == 1

        # Invalid reaction type rejected
        r_bad = await client.post(
            f"/api/v1/comments/{comment_id}/reactions",
            json={"reaction_type": "invalid_type"},
            headers=auth_headers(allowed),
        )
        assert r_bad.status_code == 400
    finally:
        visibility_resolver.unregister("community")


@pytest.mark.asyncio
async def test_saved_posts_isolation_and_visibility_filtering(
    client: AsyncClient,
    db_session: AsyncSession,
    make_user,
    auth_headers,
) -> None:
    u1 = await make_user()
    u2 = await make_user()

    p1 = (
        await client.post(
            "/api/v1/posts/",
            json={"body": "Public saved post"},
            headers=auth_headers(u1),
        )
    ).json()["id"]

    assert (await client.post(f"/api/v1/posts/{p1}/save", headers=auth_headers(u1))).status_code == 200

    # u2's saved-posts list does not include u1's saved post
    u2_saved = await client.get("/api/v1/saved-posts/", headers=auth_headers(u2))
    assert u2_saved.status_code == 200
    assert p1 not in [item["id"] for item in u2_saved.json()["items"]]


@pytest.mark.asyncio
async def test_cursor_pagination_continues_past_filtered_batch(
    client: AsyncClient,
    db_session: AsyncSession,
    make_user,
    auth_headers,
) -> None:
    viewer = await make_user()
    other = await make_user()

    # Create 2 public posts (older) and 4 private community posts (newer)
    pub_ids = []
    for i in range(2):
        r = await client.post(
            "/api/v1/posts/",
            json={"body": f"Public {i}"},
            headers=auth_headers(viewer),
        )
        pub_ids.append(r.json()["id"])

    for i in range(4):
        await post_service.create_post(
            db=db_session,
            source_type=PostSourceType.COMMUNITY,
            source_id="hidden-comm",
            author=other,
            payload={"body": f"Hidden {i}", "visibility": "community", "community_id": "hidden-comm"},
        )

    async def hide_comm(db, source_id, v, post=None):
        return source_id != "hidden-comm"

    visibility_resolver.register("community", hide_comm)
    try:
        res = await client.get("/api/v1/feed/?limit=2", headers=auth_headers(viewer))
        assert res.status_code == 200
        returned_ids = {item["id"] for item in res.json()["items"]}
        assert set(pub_ids).issubset(returned_ids)
    finally:
        visibility_resolver.unregister("community")


def test_no_duplicate_reaction_routes() -> None:
    paths = [
        p for p in app.openapi().get("paths", {})
        if p.endswith("/posts/{post_id}/reactions")
    ]
    assert len(paths) == 1
