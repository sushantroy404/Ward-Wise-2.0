import pytest
from backend.app.models.post import PostSourceType
from backend.app.models.user import User, UserRole
from backend.app.schemas.common import CursorPaginatedResponse
from backend.app.schemas.post import FeedFilterParams
from backend.app.services.fake_post_service import fake_post_service
from backend.app.services.visibility_resolver import visibility_resolver


@pytest.mark.asyncio
async def test_fake_post_service_full_lifecycle():
    fake_post_service.reset()

    author = User(id="user_p2", full_name="P2 Dev", username="p2dev", role=UserRole.CITIZEN)

    # 1. Create Post
    post = await fake_post_service.create_post(
        source_type="community",
        source_id="comm_123",
        author=author,
        payload={"content": "Community announcement", "scope": "ward", "ward_number": 3},
    )
    assert post.id is not None
    assert post.body == "Community announcement"
    assert post.source_type == "community"

    # 2. Visibility Resolver blocking
    async def hide_comm_123(db, source_id: str, viewer: User = None, post = None):
        return False

    visibility_resolver.register("community", hide_comm_123)

    feed = await fake_post_service.list_global_feed(
        db=None,
        params=FeedFilterParams(limit=10),
        current_user=author,
    )
    assert isinstance(feed, CursorPaginatedResponse)
    assert len(feed.items) == 0

    # Unregister resolver to restore visibility
    visibility_resolver.unregister("community")

    feed = await fake_post_service.list_global_feed(
        db=None,
        params=FeedFilterParams(limit=10),
        current_user=author,
    )
    assert len(feed.items) == 1

    # 3. React and Save
    react_res = await fake_post_service.react(db=None, post_id=post.id, reaction_type="like", current_user=author)
    assert react_res["action"] == "added"
    assert post.like_count == 1

    save_res = await fake_post_service.save(db=None, post_id=post.id, current_user=author)
    assert save_res["saved"] is True

    # 4. Soft delete
    await fake_post_service.delete_post(db=None, post_id=post.id, current_user=author)
    assert post.is_deleted is True

    # 5. Restore
    await fake_post_service.restore_post(db=None, post_id=post.id, current_user=author)
    assert post.is_deleted is False
