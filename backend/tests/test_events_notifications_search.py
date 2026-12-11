"""Comprehensive tests for Events, RSVPs, Notifications, Search, and EventBus Subscribers."""

import uuid
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
from typing import Optional
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.app.core.events import DomainEventBus, event_bus
from backend.app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from backend.app.db.base import Base
from backend.app.modules.communities.models import Community, CommunityVisibility
from backend.app.modules.communities.schemas import CommunityCreate
from backend.app.modules.communities.service import CommunityService
from backend.app.modules.events.models import Event, EventRSVP, EventStatus, EventVisibility, RSVPStatus
from backend.app.modules.events.schemas import CheckInRequest, EventCreate, EventUpdate, RSVPCreate
from backend.app.modules.events.service import EventService
from backend.app.modules.notifications.models import Notification, NotificationType
from backend.app.modules.notifications.schemas import NotificationCreate, NotificationPreferenceUpdate
from backend.app.modules.notifications.service import NotificationEventSubscriber, NotificationService
from backend.app.modules.search.service import SearchService
from backend.app.services.fake_post_service import fake_post_service


@dataclass
class FakeUser:
    id: str
    email: str
    role: str = "citizen"
    ward_number: Optional[int] = 4
    municipality: str = "Dhulikhel"


TEST_DB_URL = "sqlite+aiosqlite:///:memory:"
engine = create_async_engine(TEST_DB_URL, echo=False)
SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
def organizer():
    return FakeUser(id=str(uuid.uuid4()), email="organizer@wardwise.np", role="citizen")


@pytest.fixture
def attendee_1():
    return FakeUser(id=str(uuid.uuid4()), email="attendee1@wardwise.np", role="citizen")


@pytest.fixture
def attendee_2():
    return FakeUser(id=str(uuid.uuid4()), email="attendee2@wardwise.np", role="citizen")


@pytest.fixture
def attendee_3():
    return FakeUser(id=str(uuid.uuid4()), email="attendee3@wardwise.np", role="citizen")


# =============================================================================
# Event & RSVP Tests
# =============================================================================

@pytest.mark.asyncio
async def test_event_create_and_community_feed_integration(db: AsyncSession, organizer: FakeUser):
    """Test creating an event with community feed announcement integration."""
    fake_post_service.reset()
    service = EventService(db, post_service=fake_post_service)

    now = datetime.now(timezone.utc)
    payload = EventCreate(
        title="Dhulikhel Town Hall",
        description="Public discussion on ward projects.",
        starts_at=now + timedelta(days=2),
        ends_at=now + timedelta(days=2, hours=3),
        location="Ward 4 Community Hall",
        ward_number=4,
        announce_to_community=True,
    )

    event = await service.create_event(organizer, payload)
    assert event.id is not None
    assert event.title == "Dhulikhel Town Hall"
    assert event.post_id is not None  # Successfully announced via PostService fake

    # Retrieve post from fake_post_service
    post = await fake_post_service.get_post(db=None, post_id=event.post_id)
    assert post is not None
    assert post.source_type == "event"
    assert post.source_id == event.id


@pytest.mark.asyncio
async def test_rsvp_capacity_and_waitlist_auto_promotion(
    db: AsyncSession, organizer: FakeUser, attendee_1: FakeUser, attendee_2: FakeUser, attendee_3: FakeUser
):
    """Test RSVP capacity limits and automatic promotion from waitlist when spot opens."""
    service = EventService(db)
    now = datetime.now(timezone.utc)

    # Event with capacity of 1
    event = await service.create_event(
        organizer,
        EventCreate(
            title="Limited Workshop",
            description="Only 1 seat available",
            starts_at=now + timedelta(days=1),
            ends_at=now + timedelta(days=1, hours=2),
            location="Library Room 2",
            capacity=1,
        ),
    )

    # Attendee 1 RSVPs -> GOING
    r1 = await service.rsvp_event(attendee_1, event.id, RSVPCreate(status=RSVPStatus.GOING))
    assert r1.status == RSVPStatus.GOING

    # Attendee 2 RSVPs -> WAITLIST (since capacity is 1)
    r2 = await service.rsvp_event(attendee_2, event.id, RSVPCreate(status=RSVPStatus.GOING))
    assert r2.status == RSVPStatus.WAITLIST

    # Attendee 3 RSVPs -> WAITLIST
    r3 = await service.rsvp_event(attendee_3, event.id, RSVPCreate(status=RSVPStatus.GOING))
    assert r3.status == RSVPStatus.WAITLIST

    ev = await service.get_event(event.id)
    assert ev.going_count == 1
    assert ev.waitlist_count == 2

    # Attendee 1 cancels (changes RSVP to NOT_GOING)
    await service.rsvp_event(attendee_1, event.id, RSVPCreate(status=RSVPStatus.NOT_GOING))

    # Attendee 2 (earliest waitlisted) should be automatically promoted to GOING
    ev_updated = await service.get_event(event.id)
    assert ev_updated.going_count == 1
    assert ev_updated.waitlist_count == 1

    r2_check = await service.get_event(event.id, viewer=attendee_2)
    assert r2_check.user_rsvp_status == RSVPStatus.GOING


@pytest.mark.asyncio
async def test_check_in_attendee(db: AsyncSession, organizer: FakeUser, attendee_1: FakeUser, attendee_2: FakeUser):
    """Test attendance check-in authorization and status verification."""
    service = EventService(db)
    now = datetime.now(timezone.utc)

    event = await service.create_event(
        organizer,
        EventCreate(
            title="Blood Donation Camp",
            description="Ward health camp",
            starts_at=now + timedelta(days=1),
            ends_at=now + timedelta(days=1, hours=4),
            location="Red Cross Center",
        ),
    )

    await service.rsvp_event(attendee_1, event.id, RSVPCreate(status=RSVPStatus.GOING))

    # Negative test: Attendee 2 cannot check in Attendee 1 (only organizer can check in)
    with pytest.raises(ForbiddenException):
        await service.check_in_attendee(actor=attendee_2, event_id=event.id, target_user_id=attendee_1.id)

    # Organizer checks in Attendee 1
    res = await service.check_in_attendee(actor=organizer, event_id=event.id, target_user_id=attendee_1.id)
    assert res.checked_in is True
    assert res.checked_in_at is not None


# =============================================================================
# Notification & EventBus Subscriber Tests
# =============================================================================

@pytest.mark.asyncio
async def test_notification_deduplication_and_grouping(db: AsyncSession, organizer: FakeUser, attendee_1: FakeUser):
    """Test grouping / de-duplication rules for rapid notifications."""
    service = NotificationService(db)

    # First reaction notification
    n1 = await service.create_notification(
        NotificationCreate(
            recipient_id=organizer.id,
            type=NotificationType.POST_REACTION,
            actor_id=attendee_1.id,
            target_type="post",
            target_id="post_999",
            payload={"count": 1, "reaction_type": "like"},
            group_key="post:post_999:reactions",
        )
    )

    # Second reaction on same post -> grouped into n1 instead of creating duplicate
    n2 = await service.create_notification(
        NotificationCreate(
            recipient_id=organizer.id,
            type=NotificationType.POST_REACTION,
            actor_id="user_random",
            target_type="post",
            target_id="post_999",
            payload={"reaction_type": "like"},
            group_key="post:post_999:reactions",
        )
    )

    assert n1.id == n2.id
    assert n2.payload["count"] == 2

    # Verify unread count is 1
    unread = await service.get_unread_count(organizer.id)
    assert unread.unread_count == 1

    # Mark as read
    await service.mark_as_read(organizer.id, n1.id)
    unread_after = await service.get_unread_count(organizer.id)
    assert unread_after.unread_count == 0


@pytest.mark.asyncio
async def test_event_bus_subscriber_notification_pipeline(
    db: AsyncSession, organizer: FakeUser, attendee_1: FakeUser
):
    """Test that domain events trigger user notifications through NotificationEventSubscriber."""
    subscriber = NotificationEventSubscriber(SessionLocal, bus=event_bus)
    subscriber.register_listeners()

    # Emit event.rsvp
    await event_bus.emit(
        "event.rsvp",
        {
            "event_id": "event_abc",
            "user_id": attendee_1.id,
            "status": "going",
            "event_title": "Ward Meetup",
            "organizer_id": organizer.id,
        },
    )

    # Check that organizer received notification
    notif_service = NotificationService(db)
    notifs, _ = await notif_service.list_notifications(organizer.id)
    assert len(notifs) >= 1
    assert notifs[0].type == NotificationType.EVENT_RSVP
    assert notifs[0].actor_id == attendee_1.id


# =============================================================================
# Search & Suggestions Tests
# =============================================================================

@pytest.mark.asyncio
async def test_search_and_suggestions(db: AsyncSession, organizer: FakeUser):
    """Test unified search and instant suggestions across communities and events."""
    comm_service = CommunityService(db)
    event_service = EventService(db)
    search_service = SearchService(db, comm_service, event_service)

    # 1. Create a public community
    await comm_service.create_community(
        creator=organizer,
        payload=CommunityCreate(
            name="Dhulikhel Environmental Coalition",
            description="Preserving nature and local greenery.",
            visibility=CommunityVisibility.PUBLIC,
        ),
    )

    # 2. Create an event
    now = datetime.now(timezone.utc)
    await event_service.create_event(
        organizer,
        EventCreate(
            title="Tree Planting in Ward 4",
            description="Community initiative for reforestation.",
            starts_at=now + timedelta(days=3),
            ends_at=now + timedelta(days=3, hours=3),
            location="Ward 4 Ridge",
            ward_number=4,
        ),
    )

    # 3. Search for "tree" -> finds event
    res1 = await search_service.search("tree")
    assert len(res1.events) == 1
    assert res1.events[0].title == "Tree Planting in Ward 4"

    # 4. Search for "environmental" -> finds community
    res2 = await search_service.search("environmental")
    assert len(res2.communities) == 1
    assert "Environmental" in res2.communities[0].name

    # 5. Search suggestions for "Dhuli"
    suggestions = await search_service.get_suggestions("Dhuli")
    assert len(suggestions) >= 1
    assert any("Dhulikhel Environmental Coalition" in s.text for s in suggestions)
