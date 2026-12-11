import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.app.models.user import User
from backend.app.modules.communities.models import (
    Community,
    CommunityMemberRole,
    CommunityMembershipStatus,
    CommunityVisibility,
)
from backend.app.modules.communities.service import CommunityService
from backend.app.modules.communities.schemas import CommunityCreate, CommunityRuleCreate
from backend.app.services.post_service import post_service
from backend.app.services.visibility_resolver import visibility_resolver
from backend.app.schemas.post import PostCreate
from backend.app.modules.communities.permissions import register_community_visibility


@pytest.mark.asyncio
async def test_community_post_visibility_integration(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
):
    """Test creating a private community, posting via PostService, and verifying visibility filtering."""
    register_community_visibility()

    # Query users created by citizen_headers and another_citizen_headers fixtures
    result_a = await db_session.execute(select(User).where(User.username == "test_citizen"))
    citizen_user = result_a.scalar_one()

    result_b = await db_session.execute(select(User).where(User.username == "another_citizen"))
    another_citizen_user = result_b.scalar_one()

    # 1. Create a private community with citizen_user as creator/owner
    comm_service = CommunityService(db_session)
    comm_in = CommunityCreate(
        name="Ward 4 Neighborhood Watch",
        description="Private community for Ward 4 residents",
        visibility=CommunityVisibility.PRIVATE,
        rules=[CommunityRuleCreate(title="Respect neighbors", description="Be kind to all neighbors", order=1)],
    )
    community = await comm_service.create_community(creator=citizen_user, payload=comm_in)
    assert community.id is not None

    # 2. citizen_user creates a post into this community feed via PostService
    post_in = PostCreate(
        body="Private community update: watch patrol tonight at 9 PM.",
        type="text",
        language="en",
        source_type="community",
        source_id=community.id,
        visibility="public",  # public within the community
    )
    post = await post_service.create_post(
        db=db_session,
        source_type="community",
        source_id=community.id,
        author=citizen_user,
        payload=post_in,
    )
    assert post.id is not None
    assert post.source_type == "community"
    assert post.source_id == community.id

    # 3. citizen_user (owner/member) views global feed -> post IS included
    feed_owner = await post_service.list_global_feed(
        db=db_session,
        viewer=citizen_user,
        limit=10,
    )
    assert any(p.id == post.id for p in feed_owner.items)

    # 4. another_citizen_user (non-member) views global feed -> post is NOT included
    feed_outsider = await post_service.list_global_feed(
        db=db_session,
        viewer=another_citizen_user,
        limit=10,
    )
    assert not any(p.id == post.id for p in feed_outsider.items)

    # 5. Anonymous viewer (viewer=None) -> post is NOT included
    feed_anon = await post_service.list_global_feed(
        db=db_session,
        viewer=None,
        limit=10,
    )
    assert not any(p.id == post.id for p in feed_anon.items)

    # 6. another_citizen_user requests to join -> status is PENDING
    membership = await comm_service.join_community(
        community_id=community.id,
        user=another_citizen_user,
    )
    assert membership.status == CommunityMembershipStatus.PENDING

    # While pending, still cannot see the post
    feed_pending = await post_service.list_global_feed(
        db=db_session,
        viewer=another_citizen_user,
        limit=10,
    )
    assert not any(p.id == post.id for p in feed_pending.items)

    # 7. Owner approves membership
    approved_membership = await comm_service.approve_membership(
        actor=citizen_user,
        community_id=community.id,
        target_user_id=another_citizen_user.id,
    )
    assert approved_membership.status == CommunityMembershipStatus.ACTIVE

    # 8. Now approved member views global feed -> post IS included!
    feed_approved = await post_service.list_global_feed(
        db=db_session,
        viewer=another_citizen_user,
        limit=10,
    )
    assert any(p.id == post.id for p in feed_approved.items)

    # Also list_posts_by_source allows approved member
    source_posts = await post_service.list_posts_by_source(
        db=db_session,
        source_type="community",
        source_id=community.id,
        viewer=another_citizen_user,
        limit=10,
    )
    assert any(p.id == post.id for p in source_posts.items)
