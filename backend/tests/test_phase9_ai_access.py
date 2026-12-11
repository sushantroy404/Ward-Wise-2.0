"""Phase 9 Integration Tests: ContentAccessService Visibility & Bounded Sanitization."""

import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException
from backend.app.models.post import PostSourceType, PostType
from backend.app.models.user import User, UserRole
from backend.app.modules.communities.models import Community, CommunityMemberRole, CommunityMembership, CommunityMembershipStatus, CommunityVisibility
from backend.app.services.content_access_service import content_access_service
from backend.app.services.post_service import post_service
from backend.app.services.visibility_resolver import visibility_resolver


async def _create_user(db: AsyncSession, name: str) -> User:
    u = User(
        id=str(uuid.uuid4()),
        email=f"{name}_{uuid.uuid4().hex[:6]}@example.com",
        username=f"{name}_{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        full_name=f"User {name}",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db.add(u)
    await db.flush()
    return u


@pytest.mark.asyncio
async def test_private_community_post_ai_access_denied_for_non_member(db_session: AsyncSession):
    member = await _create_user(db_session, "member")
    outsider = await _create_user(db_session, "outsider")

    priv_comm = Community(
        id=str(uuid.uuid4()),
        name="Private Ward Group",
        slug=f"priv-{uuid.uuid4().hex[:6]}",
        description="Private",
        visibility=CommunityVisibility.PRIVATE,
        ward_number=4,
        member_count=1,
        creator_id=member.id,
    )
    db_session.add(priv_comm)
    db_session.add(
        CommunityMembership(
            community_id=priv_comm.id,
            user_id=member.id,
            role=CommunityMemberRole.OWNER,
            status=CommunityMembershipStatus.ACTIVE,
        )
    )
    await db_session.flush()

    async def check_comm(db, source_id, viewer, post=None):
        if not viewer:
            return False
        return viewer.id == member.id

    visibility_resolver.register("community", check_comm)
    try:
        post = await post_service.create_post(
            db=db_session,
            source_type=PostSourceType.COMMUNITY,
            source_id=priv_comm.id,
            author=member,
            payload={"body": "Secret community discussion " * 5, "type": PostType.TEXT},
        )

        # Non-member rejected with ForbiddenException (403)
        with pytest.raises(ForbiddenException):
            await content_access_service.get_accessible_content(
                db_session, outsider, "post", post.id
            )

        # Member gets bounded, sanitized content
        accessible = await content_access_service.get_accessible_content(
            db_session, member, "post", post.id, max_chars=20
        )
        assert accessible.target_id == post.id
        assert len(accessible.text) == 20
        assert accessible.truncated is True
        assert accessible.author_label == member.full_name
    finally:
        visibility_resolver.unregister("community")
