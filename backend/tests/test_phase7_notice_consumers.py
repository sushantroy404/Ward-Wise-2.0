"""Phase 7 Tests: Notice Notifications, Explore, and Search (no unpublished draft leakage)."""

import uuid
from contextlib import asynccontextmanager
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.post import Post, PostScope, PostSourceType, PostStatus, PostType, PostVisibility
from backend.app.models.user import User, UserRole
from backend.app.modules.explore.service import ExploreService
from backend.app.modules.notifications.models import Notification
from backend.app.modules.notifications.service import NotificationEventSubscriber
from backend.app.modules.search.service import SearchService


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
async def test_notice_published_and_deadline_notifications(db_session: AsyncSession):
    u_ward4 = await _create_user(db_session, ward=4)
    u_ward1 = await _create_user(db_session, ward=1)

    @asynccontextmanager
    async def session_ctx():
        yield db_session

    sub = NotificationEventSubscriber(session_factory=session_ctx)
    await sub.handle_notice_published(
        "notice.published",
        {"notice_id": "n-100", "ward_number": 4, "title": "Ward 4 Tax Deadline"},
    )
    await sub.handle_notice_deadline_approaching(
        "notice.deadline_approaching",
        {"notice_id": "n-100", "ward_number": 4, "title": "Ward 4 Tax Deadline"},
    )

    n4 = (await db_session.execute(select(Notification).where(Notification.recipient_id == u_ward4.id))).scalars().all()
    n1 = (await db_session.execute(select(Notification).where(Notification.recipient_id == u_ward1.id))).scalars().all()
    assert len(n4) == 2
    assert len(n1) == 0


@pytest.mark.asyncio
async def test_no_unpublished_notice_leakage_in_explore_and_search(db_session: AsyncSession):
    u = await _create_user(db_session, ward=4)

    pub_notice = Post(
        id=str(uuid.uuid4()),
        author_id=None,
        type=PostType.NOTICE,
        body="Published Ward 4 Water Notice",
        source_type=PostSourceType.GOVERNMENT_NOTICE,
        source_id=str(uuid.uuid4()),
        visibility=PostVisibility.PUBLIC,
        scope=PostScope.WARD,
        status=PostStatus.PUBLISHED,
        ward_number=4,
    )
    draft_notice = Post(
        id=str(uuid.uuid4()),
        author_id=None,
        type=PostType.NOTICE,
        body="Unpublished Secret Draft Notice",
        source_type=PostSourceType.GOVERNMENT_NOTICE,
        source_id=str(uuid.uuid4()),
        visibility=PostVisibility.PUBLIC,
        scope=PostScope.WARD,
        status=PostStatus.DRAFT,
        ward_number=4,
    )
    db_session.add_all([pub_notice, draft_notice])
    await db_session.flush()

    explore_res = await ExploreService(db_session).get_explore(viewer=u, limit=10)
    explore_ids = [p.id for p in explore_res.government_notices]
    assert pub_notice.id in explore_ids
    assert draft_notice.id not in explore_ids

    search_res = await SearchService(db_session).search("Notice", viewer=u, entity_type="post")
    search_ids = [p.id for p in search_res.posts]
    assert pub_notice.id in search_ids
    assert draft_notice.id not in search_ids
