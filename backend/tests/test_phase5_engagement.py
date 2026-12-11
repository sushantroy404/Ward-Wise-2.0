"""Phase 5 Engagement Tests: Events, Explore, Search, and Notifications."""

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException
from backend.app.models.post import Post, PostScope, PostSourceType, PostStatus, PostType, PostVisibility
from backend.app.models.user import User, UserRole
from backend.app.modules.communities.models import Community, CommunityVisibility
from backend.app.modules.events.models import Event, EventStatus, EventVisibility, RSVPStatus
from backend.app.modules.events.schemas import EventCreate, RSVPCreate
from backend.app.modules.events.service import EventService
from backend.app.modules.explore.service import ExploreService
from backend.app.modules.notifications.models import NotificationType
from backend.app.modules.notifications.schemas import NotificationCreate, NotificationPreferenceUpdate
from backend.app.modules.notifications.service import NotificationEventSubscriber, NotificationService
from backend.app.modules.search.service import SearchService


async def _create_user(db: AsyncSession, username: str, ward: int = 4) -> User:
    u = User(
        id=str(uuid.uuid4()),
        email=f"{username}_{uuid.uuid4().hex[:6]}@example.com",
        username=f"{username}_{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        full_name=f"User {username}",
        role=UserRole.CITIZEN,
        ward_number=ward,
        is_active=True,
    )
    db.add(u)
    await db.flush()
    return u


@pytest.mark.asyncio
async def test_event_rsvp_capacity_waitlist_and_attendee_visibility(db_session: AsyncSession):
    org = await _create_user(db_session, "org")
    u1 = await _create_user(db_session, "u1")
    u2 = await _create_user(db_session, "u2")
    u3 = await _create_user(db_session, "u3")

    svc = EventService(db_session)
    now = datetime.now(timezone.utc)
    ev = await svc.create_event(
        org,
        EventCreate(
            title="Ward 4 Cleanup",
            description="Cleaning the chowk together.",
            starts_at=now + timedelta(days=1),
            ends_at=now + timedelta(days=1, hours=2),
            location="Dhulikhel Chowk",
            ward_number=4,
            category="environment",
            capacity=1,
            announce_to_community=False,
        ),
    )

    # u1 gets GOING
    r1 = await svc.rsvp_event(u1, ev.id, RSVPCreate(status=RSVPStatus.GOING))
    assert r1.status == RSVPStatus.GOING

    # u2 exceeds capacity -> WAITLIST
    r2 = await svc.rsvp_event(u2, ev.id, RSVPCreate(status=RSVPStatus.GOING))
    assert r2.status == RSVPStatus.WAITLIST

    # Non-organizer sees only GOING attendees (u1), not waitlisted u2
    public_attendees = await svc.list_attendees(ev.id, viewer=u3)
    assert len(public_attendees) == 1
    assert public_attendees[0].user_id == u1.id

    # Organizer sees both GOING and WAITLIST
    org_attendees = await svc.list_attendees(ev.id, viewer=org)
    assert len(org_attendees) == 2

    # u1 cancels -> u2 auto-promoted to GOING
    await svc.rsvp_event(u1, ev.id, RSVPCreate(status=RSVPStatus.NOT_GOING))
    updated_attendees = await svc.list_attendees(ev.id, viewer=u3)
    assert len(updated_attendees) == 1
    assert updated_attendees[0].user_id == u2.id


@pytest.mark.asyncio
async def test_explore_aggregation_and_deterministic_ranking(db_session: AsyncSession):
    u = await _create_user(db_session, "explorer", ward=4)

    c1 = Community(
        id=str(uuid.uuid4()),
        name="Ward 4 Youth",
        slug=f"w4-youth-{uuid.uuid4().hex[:6]}",
        description="Youth club",
        visibility=CommunityVisibility.PUBLIC,
        ward_number=4,
        member_count=50,
        creator_id=u.id,
    )
    c2 = Community(
        id=str(uuid.uuid4()),
        name="Ward 1 Farmers",
        slug=f"w1-farm-{uuid.uuid4().hex[:6]}",
        description="Farmers",
        visibility=CommunityVisibility.PUBLIC,
        ward_number=1,
        member_count=100,
        creator_id=u.id,
    )
    db_session.add_all([c1, c2])

    notice_post = Post(
        id=str(uuid.uuid4()),
        author_id=None,
        type=PostType.NOTICE,
        body="Official Water Supply Notice for Ward 4",
        source_type=PostSourceType.GOVERNMENT_NOTICE,
        source_id=str(uuid.uuid4()),
        visibility=PostVisibility.PUBLIC,
        scope=PostScope.WARD,
        status=PostStatus.PUBLISHED,
        ward_number=4,
    )
    db_session.add(notice_post)
    await db_session.flush()

    svc = ExploreService(db_session)
    res1 = await svc.get_explore(viewer=u, limit=5)
    res2 = await svc.get_explore(viewer=u, limit=5)

    assert res1.ranking_metadata["deterministic"] is True
    assert res1.trending_communities[0].id == c2.id  # 100 members > 50
    assert res1.suggested_communities[0].id == c1.id  # Ward 4 match prioritized
    assert any(p.id == notice_post.id for p in res1.government_notices)
    assert [c.id for c in res1.trending_communities] == [c.id for c in res2.trending_communities]


@pytest.mark.asyncio
async def test_search_escaping_min_length_and_visibility(db_session: AsyncSession):
    u = await _create_user(db_session, "searcher", ward=4)
    priv_comm = Community(
        id=str(uuid.uuid4()),
        name="Secret 100% Club",
        slug=f"secret-{uuid.uuid4().hex[:6]}",
        description="Private",
        visibility=CommunityVisibility.PRIVATE,
        ward_number=4,
        member_count=5,
        creator_id=u.id,
    )
    pub_comm = Community(
        id=str(uuid.uuid4()),
        name="Dhulikhel 100% Clean",
        slug=f"clean-{uuid.uuid4().hex[:6]}",
        description="Public",
        visibility=CommunityVisibility.PUBLIC,
        ward_number=4,
        member_count=10,
        creator_id=u.id,
    )
    db_session.add_all([priv_comm, pub_comm])
    await db_session.flush()

    svc = SearchService(db_session)

    # Min length < 2 returns empty
    short_res = await svc.search("a", viewer=None)
    assert short_res.total == 0

    # Wildcard '%' is escaped, so searching '%' only matches literal '%' in pub_comm, not everything
    esc_res = await svc.search("100%", viewer=None)
    comm_ids = [c.id for c in esc_res.communities]
    assert pub_comm.id in comm_ids
    assert priv_comm.id not in comm_ids  # Private hidden from anonymous viewer

    # User search works
    user_res = await svc.search("searcher", viewer=None, entity_type="user")
    assert any(usr.id == u.id for usr in user_res.users)


@pytest.mark.asyncio
async def test_notifications_idor_grouping_and_notice_handler(db_session: AsyncSession):
    u1 = await _create_user(db_session, "notif_u1", ward=4)
    u2 = await _create_user(db_session, "notif_u2", ward=4)

    svc = NotificationService(db_session)

    # Grouping / deduplication
    n1 = await svc.create_notification(
        NotificationCreate(
            recipient_id=u1.id,
            type=NotificationType.POST_REACTION,
            actor_id=u2.id,
            target_type="post",
            target_id="post-1",
            payload={"reaction_type": "like"},
            group_key="post:post-1:reactions",
        )
    )
    n2 = await svc.create_notification(
        NotificationCreate(
            recipient_id=u1.id,
            type=NotificationType.POST_REACTION,
            actor_id=u2.id,
            target_type="post",
            target_id="post-1",
            payload={"reaction_type": "like"},
            group_key="post:post-1:reactions",
        )
    )
    assert n1.id == n2.id
    assert n2.payload["count"] == 2

    # IDOR protection: u2 cannot mark u1's notification as read
    with pytest.raises(ForbiddenException):
        await svc.mark_as_read(u2.id, n1.id)

    # Preferences update
    prefs = await svc.update_preferences(u1.id, NotificationPreferenceUpdate(event_reminders=False))
    assert prefs.event_reminders is False
