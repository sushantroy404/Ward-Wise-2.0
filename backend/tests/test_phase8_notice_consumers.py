"""Phase 8 Tests: Notice Event Consumers, Idempotency, and Withdrawal from Explore/Search."""

import uuid
from contextlib import asynccontextmanager
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.post import PostScope, PostSourceType, PostStatus, PostType
from backend.app.models.user import User, UserRole
from backend.app.modules.explore.service import ExploreService
from backend.app.modules.notifications.models import Notification
from backend.app.modules.notifications.service import NotificationEventSubscriber
from backend.app.modules.search.service import SearchService
from backend.app.services.post_service import PostService


async def _create_user(db: AsyncSession, ward: int = 4) -> User:
    u = User(
        id=str(uuid.uuid4()),
        email=f"u_{uuid.uuid4().hex[:6]}@example.com",
        username=f"u_{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        full_name="Ward Citizen",
        role=UserRole.CITIZEN,
        ward_number=ward,
        is_active=True,
    )
    db.add(u)
    await db.flush()
    return u


@pytest.mark.asyncio
async def test_notice_published_idempotency_and_withdraw_hides_from_explore_search(db_session: AsyncSession):
    u = await _create_user(db_session, ward=4)

    @asynccontextmanager
    async def session_ctx():
        yield db_session

    sub = NotificationEventSubscriber(session_factory=session_ctx)
    # Re-delivery of notice.published is idempotent via group_key
    await sub.handle_notice_published("notice.published", {"notice_id": "n-200", "ward_number": 4, "title": "Tax Notice"})
    await sub.handle_notice_published("notice.published", {"notice_id": "n-200", "ward_number": 4, "title": "Tax Notice"})

    notif_count = (
        await db_session.execute(select(func.count(Notification.id)).where(Notification.recipient_id == u.id))
    ).scalar()
    assert notif_count == 1

    # Publish notice to canonical feed
    post_svc = PostService()
    notice_id = str(uuid.uuid4())
    post = await post_svc.create_post(
        db=db_session,
        source_type="government_notice",
        source_id=notice_id,
        author=None,
        payload={"body": "Ward 4 Tax Notice", "type": PostType.NOTICE, "scope": PostScope.WARD, "ward_number": 4},
        system=True,
    )

    # Visible in Explore and Search
    exp1 = await ExploreService(db_session).get_explore(viewer=u, limit=10)
    assert any(p.id == post.id for p in exp1.government_notices)
    srch1 = await SearchService(db_session).search("Tax Notice", viewer=u, entity_type="post")
    assert any(p.id == post.id for p in srch1.posts)

    # Withdraw notice -> hidden from Explore and Search
    await post_svc.withdraw_post_by_source(db_session, "government_notice", notice_id)
    exp2 = await ExploreService(db_session).get_explore(viewer=u, limit=10)
    assert not any(p.id == post.id for p in exp2.government_notices)
    srch2 = await SearchService(db_session).search("Tax Notice", viewer=u, entity_type="post")
    assert not any(p.id == post.id for p in srch2.posts)
