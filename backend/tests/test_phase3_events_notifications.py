"""Unit and integration tests for Phase 3: Events, Notifications, and Search.

Owned by Person 2 (Communities & Engagement).
Tests RSVP capacity and waitlist promotion, permissions, event lifecycle,
notification grouping / de-duplication, cursor pagination, and DomainEventBus consumer integration.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# Models
from app.modules.communities.models import Community
from app.modules.events.models import Event, EventRSVP
from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.events.service import EventService
from app.modules.notifications.event_bus import (
    DomainEvent,
    InMemoryDomainEventBus,
    setup_notification_event_handlers,
)
from app.modules.notifications.service import NotificationService
from app.modules.search.service import SearchService
from app.services.p2_contracts import (
    AuthenticatedUser,
    Base,
    StubNotificationDispatcher,
    StubPostService,
)


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session: Session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def event_bus() -> InMemoryDomainEventBus:
    return InMemoryDomainEventBus()


@pytest.fixture()
def stub_posts() -> StubPostService:
    return StubPostService()


@pytest.fixture()
def stub_dispatcher() -> StubNotificationDispatcher:
    return StubNotificationDispatcher()


@pytest.fixture()
def event_service(
    db_session: Session,
    stub_posts: StubPostService,
    event_bus: InMemoryDomainEventBus,
) -> EventService:
    return EventService(db_session, post_service=stub_posts, event_bus=event_bus)


@pytest.fixture()
def notification_service(
    db_session: Session,
    stub_dispatcher: StubNotificationDispatcher,
) -> NotificationService:
    return NotificationService(db_session, dispatcher=stub_dispatcher)


@pytest.fixture()
def search_service(
    db_session: Session,
    stub_posts: StubPostService,
) -> SearchService:
    return SearchService(db_session, post_service=stub_posts)


# -----------------------------------------------------------------------------
# 1. Event Creation, Update, Cancel, and Feed Integration
# -----------------------------------------------------------------------------

def test_create_event_and_community_feed_integration(
    event_service: EventService,
    stub_posts: StubPostService,
    event_bus: InMemoryDomainEventBus,
) -> None:
    published_events: list[dict] = []
    event_bus.subscribe("event.published", lambda evt: published_events.append(evt.payload))

    organizer = AuthenticatedUser(id="org-1", name="Priya Sharma", role="citizen")
    now = datetime.now(timezone.utc)
    event = event_service.create_event(
        organizer=organizer,
        title="Ward 4 Town Hall Meeting",
        description="Public discussion on local roads and sanitation.",
        starts_at=now + timedelta(days=2),
        ends_at=now + timedelta(days=2, hours=2),
        location="Ward Office Hall",
        community_id="comm-123",
        capacity=50,
        waitlist_enabled=True,
    )

    assert event.id is not None
    assert event.slug.startswith("ward-4-town-hall-meeting")
    assert event.going_count == 0
    assert event.waitlist_count == 0
    assert len(published_events) == 1
    assert published_events[0]["event_id"] == event.id

    # Verify event was announced into the canonical community feed
    posts = stub_posts.list_community_posts("comm-123")
    assert len(posts) == 1
    assert "Ward 4 Town Hall Meeting" in posts[0].content


def test_event_update_and_cancel_permissions(
    event_service: EventService,
    event_bus: InMemoryDomainEventBus,
) -> None:
    organizer = AuthenticatedUser(id="org-1", name="Priya Sharma", role="citizen")
    now = datetime.now(timezone.utc)
    event = event_service.create_event(
        organizer=organizer,
        title="Local Cleanup Drive",
        description="Clean the riverside.",
        starts_at=now + timedelta(days=1),
        ends_at=now + timedelta(days=1, hours=3),
    )

    stranger = AuthenticatedUser(id="stranger-1", name="Stranger", role="citizen")

    # Stranger cannot update event
    with pytest.raises(PermissionError):
        event_service.update_event(event.id, stranger, title="Hijacked Title")

    # Organizer updates successfully
    updated = event_service.update_event(event.id, organizer, title="Updated Cleanup Drive")
    assert updated.title == "Updated Cleanup Drive"

    # Stranger cannot cancel event
    with pytest.raises(PermissionError):
        event_service.cancel_event(event.id, stranger)

    # Cancel emits event.cancelled
    cancelled_events: list[dict] = []
    event_bus.subscribe("event.cancelled", lambda evt: cancelled_events.append(evt.payload))
    cancelled = event_service.cancel_event(event.id, organizer, reason="Heavy rain expected")
    assert cancelled.status == "cancelled"
    assert len(cancelled_events) == 1
    assert cancelled_events[0]["event_id"] == event.id


# -----------------------------------------------------------------------------
# 2. RSVP Capacity and Automatic Waitlist Promotion
# -----------------------------------------------------------------------------

def test_rsvp_capacity_and_waitlist_promotion(
    event_service: EventService,
    event_bus: InMemoryDomainEventBus,
) -> None:
    promoted_events: list[dict] = []
    event_bus.subscribe("event.waitlist_promoted", lambda evt: promoted_events.append(evt.payload))

    organizer = AuthenticatedUser(id="org-1", name="Organizer")
    now = datetime.now(timezone.utc)
    event = event_service.create_event(
        organizer=organizer,
        title="Limited Workshop",
        description="Only 2 seats available.",
        starts_at=now + timedelta(days=3),
        ends_at=now + timedelta(days=3, hours=1),
        capacity=2,
        waitlist_enabled=True,
    )

    user1 = AuthenticatedUser(id="u-1", name="User One")
    user2 = AuthenticatedUser(id="u-2", name="User Two")
    user3 = AuthenticatedUser(id="u-3", name="User Three")

    # User 1 RSVPs going -> spot 1
    rsvp1, promoted = event_service.rsvp_event(event.id, user1, "going")
    assert rsvp1.status == "going"
    assert rsvp1.waitlist_position is None
    assert promoted is None

    # User 2 RSVPs going -> spot 2 (at capacity)
    rsvp2, promoted = event_service.rsvp_event(event.id, user2, "going")
    assert rsvp2.status == "going"
    assert promoted is None

    # User 3 RSVPs going -> waitlisted (position 1)
    rsvp3, promoted = event_service.rsvp_event(event.id, user3, "going")
    assert rsvp3.status == "waitlist"
    assert rsvp3.waitlist_position == 1
    assert promoted is None

    # Check updated event counts
    evt_refreshed = event_service.repo.get_by_id(event.id)
    assert evt_refreshed.going_count == 2
    assert evt_refreshed.waitlist_count == 1

    # User 1 changes RSVP to "not_going" -> User 3 is automatically promoted!
    _, promoted = event_service.rsvp_event(event.id, user1, "not_going")
    assert promoted is not None
    assert promoted.user_id == user3.id
    assert promoted.status == "going"
    assert promoted.waitlist_position is None

    # Verify event counts refreshed
    evt_refreshed = event_service.repo.get_by_id(event.id)
    assert evt_refreshed.going_count == 2
    assert evt_refreshed.waitlist_count == 0
    assert len(promoted_events) == 1
    assert promoted_events[0]["promoted_user_id"] == user3.id


def test_rsvp_capacity_full_without_waitlist(event_service: EventService) -> None:
    organizer = AuthenticatedUser(id="org-1", name="Organizer")
    now = datetime.now(timezone.utc)
    event = event_service.create_event(
        organizer=organizer,
        title="Strict Capacity Event",
        description="No waitlist",
        starts_at=now + timedelta(days=2),
        ends_at=now + timedelta(days=2, hours=1),
        capacity=1,
        waitlist_enabled=False,
    )

    user1 = AuthenticatedUser(id="u-1", name="User One")
    user2 = AuthenticatedUser(id="u-2", name="User Two")

    event_service.rsvp_event(event.id, user1, "going")

    with pytest.raises(ValueError, match="full capacity"):
        event_service.rsvp_event(event.id, user2, "going")


def test_attendance_check_in(event_service: EventService) -> None:
    organizer = AuthenticatedUser(id="org-1", name="Organizer")
    attendee = AuthenticatedUser(id="u-1", name="Attendee")
    now = datetime.now(timezone.utc)
    event = event_service.create_event(
        organizer=organizer,
        title="Check-in Event",
        description="Testing check-in",
        starts_at=now + timedelta(days=1),
        ends_at=now + timedelta(days=1, hours=2),
    )
    event_service.rsvp_event(event.id, attendee, "going")

    # Organizer checks in attendee
    checked = event_service.check_in_attendance(event.id, attendee.id, organizer)
    assert checked.checked_in is True
    assert checked.checked_in_at is not None


# -----------------------------------------------------------------------------
# 3. Notifications, Preferences, Grouping / De-duplication, Cursor Pagination
# -----------------------------------------------------------------------------

def test_notification_preference_suppression(
    notification_service: NotificationService,
) -> None:
    user_id = "u-optout"
    notification_service.update_preferences(user_id, civic_and_event_reminders=False)

    notif = notification_service.create_notification(
        recipient_id=user_id,
        type="event",
        message_middle="Event tomorrow!",
    )
    assert notif is None


def test_notification_deduplication_and_grouping(
    notification_service: NotificationService,
) -> None:
    recipient_id = "u-target"

    # First reaction notification
    notif1 = notification_service.create_notification(
        recipient_id=recipient_id,
        type="reaction",
        target_type="post",
        target_id="post-99",
        actor_name="Bikash",
        message_middle="Bikash liked your post",
        grouping_window_seconds=3600,
    )
    assert notif1 is not None

    # Second reaction on the same post within grouping window
    notif2 = notification_service.create_notification(
        recipient_id=recipient_id,
        type="reaction",
        target_type="post",
        target_id="post-99",
        actor_name="Sita",
        message_middle="Sita liked your post",
        grouping_window_seconds=3600,
    )

    # Must be grouped into the same notification ID
    assert notif2.id == notif1.id
    assert notif2.payload["group_count"] == 2
    assert "Bikash and 1 others" in notif2.message_middle


def test_notification_cursor_pagination_and_mark_all_read(
    notification_service: NotificationService,
) -> None:
    recipient_id = "u-pager"

    # Seed 5 notifications with staggered times
    for i in range(5):
        notification_service.create_notification(
            recipient_id=recipient_id,
            type="community",
            message_middle=f"Notification #{i}",
            grouping_window_seconds=0,
        )

    assert notification_service.get_unread_count(recipient_id) == 5

    # Page 1 (limit 2)
    page1 = notification_service.list_notifications(recipient_id, limit=2)
    assert len(page1["items"]) == 2
    assert page1["has_more"] is True
    assert page1["next_cursor"] is not None

    # Page 2 (limit 2 with cursor)
    page2 = notification_service.list_notifications(
        recipient_id, cursor=page1["next_cursor"], limit=2
    )
    assert len(page2["items"]) == 2
    assert page2["has_more"] is True

    # Mark all read
    updated_count = notification_service.mark_all_as_read(recipient_id)
    assert updated_count == 5
    assert notification_service.get_unread_count(recipient_id) == 0


# -----------------------------------------------------------------------------
# 4. DomainEventBus Consumer Subscription to Notifications
# -----------------------------------------------------------------------------

def test_domain_event_bus_translates_events_to_notifications(
    event_bus: InMemoryDomainEventBus,
    notification_service: NotificationService,
) -> None:
    setup_notification_event_handlers(event_bus, notification_service)

    # Trigger waitlist promotion event
    event_bus.publish(
        event_name="event.waitlist_promoted",
        actor_id="sys",
        payload={
            "promoted_user_id": "u-lucky",
            "event_id": "evt-777",
            "event_title": "Bagmati Civic Hackathon",
        },
    )

    unread = notification_service.list_notifications("u-lucky")["items"]
    assert len(unread) == 1
    assert "Bagmati Civic Hackathon" in unread[0].message_middle
    assert unread[0].target_to == "/events/evt-777"


# -----------------------------------------------------------------------------
# 5. Search and Suggestions
# -----------------------------------------------------------------------------

def test_search_and_autocomplete_suggestions(
    db_session: Session,
    search_service: SearchService,
    stub_posts: StubPostService,
) -> None:
    # Seed community
    c = Community(
        name="Dhulikhel Youth Council",
        slug="dhulikhel-youth-council",
        description="Youth leadership and volunteering",
        category="civic",
        province="Bagmati",
        location_label="Dhulikhel",
        created_by_user_id="user-council",
        member_count=42,
    )
    db_session.add(c)

    # Seed event
    now = datetime.now(timezone.utc)
    e = Event(
        title="Dhulikhel Marathon",
        slug="dhulikhel-marathon",
        description="Annual charity marathon run",
        starts_at=now + timedelta(days=5),
        ends_at=now + timedelta(days=5, hours=4),
        location="Dhulikhel Square",
        venue="Dhulikhel Square",
        location_label="Ward 3",
        province="Bagmati",
        organizer_user_id="org-1",
        organizer_name="Runner Club",
        status="published",
    )
    db_session.add(e)
    db_session.flush()

    # Search communities
    comm_results = search_service.search_communities("Dhulikhel")
    assert len(comm_results) == 1
    assert comm_results[0].name == "Dhulikhel Youth Council"

    # Search events
    event_results = search_service.search_events("Marathon")
    assert len(event_results) == 1
    assert event_results[0].title == "Dhulikhel Marathon"

    # Autocomplete suggestions
    suggestions = search_service.suggest("Dhulikhel", limit=5)
    assert len(suggestions) >= 2
    types = {s["type"] for s in suggestions}
    assert "community" in types
    assert "event" in types

    # Unified search
    all_results = search_service.search_all("Dhulikhel")
    assert len(all_results["communities"]) == 1
    assert len(all_results["events"]) == 1


def test_attendance_checkin_negative_auth(event_service: EventService) -> None:
    organizer = AuthenticatedUser(id="org-1", name="Organizer")
    attendee = AuthenticatedUser(id="att-1", name="Attendee")
    random_user = AuthenticatedUser(id="rand-1", name="Random Citizen")
    now = datetime.now(timezone.utc)

    event = event_service.create_event(
        organizer=organizer,
        title="Restricted Check-in Event",
        description="Only organizer can check in",
        starts_at=now + timedelta(days=1),
        ends_at=now + timedelta(days=1, hours=2),
    )
    event_service.rsvp_event(event.id, attendee, "going")

    with pytest.raises(PermissionError):
        event_service.check_in_attendance(event.id, attendee.id, random_user)


def test_multi_user_waitlist_order(event_service: EventService) -> None:
    organizer = AuthenticatedUser(id="org-1", name="Organizer")
    now = datetime.now(timezone.utc)
    event = event_service.create_event(
        organizer=organizer,
        title="Micro Workshop",
        description="1 seat only",
        starts_at=now + timedelta(days=2),
        ends_at=now + timedelta(days=2, hours=1),
        capacity=1,
        waitlist_enabled=True,
    )

    u1 = AuthenticatedUser(id="u1", name="User 1")
    u2 = AuthenticatedUser(id="u2", name="User 2")
    u3 = AuthenticatedUser(id="u3", name="User 3")

    event_service.rsvp_event(event.id, u1, "going")
    rsvp2, _ = event_service.rsvp_event(event.id, u2, "going")
    rsvp3, _ = event_service.rsvp_event(event.id, u3, "going")

    assert rsvp2.status == "waitlist"
    assert rsvp2.waitlist_position == 1
    assert rsvp3.status == "waitlist"
    assert rsvp3.waitlist_position == 2

    # When u1 leaves, u2 is promoted first (FIFO)
    _, promoted = event_service.rsvp_event(event.id, u1, "not_going")
    assert promoted is not None
    assert promoted.user_id == u2.id
    assert promoted.status == "going"

    # u3 is still on waitlist
    rsvp3_refreshed = event_service.repo.get_rsvp(event.id, u3.id)
    assert rsvp3_refreshed.status == "waitlist"
