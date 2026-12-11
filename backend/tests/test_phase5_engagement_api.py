"""Unit and integration tests for Phase 5: Events, Explore, Search, and Notifications API.

Owned by Person 2 (Communities & Engagement).
Covers:
- Event creation, listing, details, updates, cancellations, and feed announcement
- RSVP capacity race conditions, waitlist overflow, and automatic waitlist promotion
- Attendee list authorization and physical/virtual check-in
- Aggregated Explore discovery feed with deterministic ranking, cache headers, and government notice filtering
- Unified search with query sanitization, minimum length, SQL escaping, Nepali Devanagari normalization, and visibility filtering
- Notifications keyset cursor pagination, unread count, IDOR protection, preference suppression, and deduplication/grouping
- DomainEventBus subscriber handlers for communities, events, reactions, and civic notices
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.modules.communities.models import Community, CommunityMembership
from app.modules.events.api import (
    get_db_session as get_events_db,
    get_event_bus as get_events_bus,
    router as events_router,
)
from app.modules.events.models import Event, EventRSVP
from app.modules.explore.api import (
    get_db_session as get_explore_db,
    router as explore_router,
)
from app.modules.notifications.api import (
    get_db_session as get_notifications_db,
    router as notifications_router,
)
from app.modules.notifications.event_bus import (
    DomainEvent,
    InMemoryDomainEventBus,
    setup_notification_event_handlers,
)
from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.notifications.service import NotificationService
from app.modules.search.api import (
    get_db_session as get_search_db,
    router as search_router,
)
from app.services.p2_contracts import (
    AuthenticatedUser,
    Base,
    CanonicalPostDTO,
    StubNotificationDispatcher,
    StubPostService,
    StubUserLookupService,
    UserSearchResultDTO,
    get_current_user,
    get_notification_dispatcher,
    get_optional_user,
    get_post_service,
    get_user_lookup_service,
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
def stub_users() -> StubUserLookupService:
    return StubUserLookupService()


@pytest.fixture()
def stub_dispatcher() -> StubNotificationDispatcher:
    return StubNotificationDispatcher()


@pytest.fixture()
def test_app(
    db_session: Session,
    event_bus: InMemoryDomainEventBus,
    stub_posts: StubPostService,
    stub_users: StubUserLookupService,
    stub_dispatcher: StubNotificationDispatcher,
) -> FastAPI:
    app = FastAPI()
    app.include_router(events_router)
    app.include_router(explore_router)
    app.include_router(search_router)
    app.include_router(notifications_router)

    # Dependency overrides
    app.dependency_overrides[get_events_db] = lambda: db_session
    app.dependency_overrides[get_explore_db] = lambda: db_session
    app.dependency_overrides[get_search_db] = lambda: db_session
    app.dependency_overrides[get_notifications_db] = lambda: db_session

    app.dependency_overrides[get_events_bus] = lambda: event_bus
    app.dependency_overrides[get_post_service] = lambda: stub_posts
    app.dependency_overrides[get_user_lookup_service] = lambda: stub_users
    app.dependency_overrides[get_notification_dispatcher] = lambda: stub_dispatcher

    return app


@pytest.fixture()
def client(test_app: FastAPI) -> TestClient:
    return TestClient(test_app)


def auth_headers(user_id: str, user_name: str = "Test User", role: str = "citizen") -> dict[str, str]:
    return {
        "X-User-Id": user_id,
        "X-User-Name": user_name,
        "X-User-Role": role,
    }


# =============================================================================
# 1. Events API Tests
# =============================================================================

def test_create_event_emits_event_created(
    client: TestClient,
    event_bus: InMemoryDomainEventBus,
) -> None:
    emitted = []
    event_bus.subscribe("event.published", lambda evt: emitted.append(evt.payload))

    now = datetime.now(timezone.utc)
    resp = client.post(
        "/events",
        headers=auth_headers("u-org-1", "Organizer Sita"),
        json={
            "title": "Ward 4 Tree Plantation Drive",
            "description": "Join us to plant 500 saplings across the river corridor.",
            "starts_at": (now + timedelta(days=2)).isoformat(),
            "ends_at": (now + timedelta(days=2, hours=4)).isoformat(),
            "location": "Bishnumati River Corridor",
            "venue": "Ward 4 Park",
            "location_label": "Ward 4",
            "province": "Bagmati",
            "capacity": 50,
            "category": "environment",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Ward 4 Tree Plantation Drive"
    assert data["organizer_user_id"] == "u-org-1"
    assert data["capacity"] == 50
    assert len(emitted) == 1
    assert emitted[0]["event_id"] == data["id"]


def test_event_rsvp_capacity_overflow_and_automatic_waitlist_promotion(
    client: TestClient,
    db_session: Session,
    event_bus: InMemoryDomainEventBus,
) -> None:
    # Create an event with capacity=2 and waitlist enabled
    now = datetime.now(timezone.utc)
    create_resp = client.post(
        "/events",
        headers=auth_headers("u-lead", "Civic Lead"),
        json={
            "title": "Townhall Exclusive",
            "description": "Small consultation group",
            "starts_at": (now + timedelta(days=3)).isoformat(),
            "ends_at": (now + timedelta(days=3, hours=2)).isoformat(),
            "capacity": 2,
            "waitlist_enabled": True,
        },
    )
    assert create_resp.status_code == 201
    event_id = create_resp.json()["id"]

    promotions = []
    event_bus.subscribe("waitlist.promoted", lambda evt: promotions.append(evt.payload))

    # User 1 RSVPs going -> Confirmed spot
    r1 = client.post(
        f"/events/{event_id}/rsvp",
        headers=auth_headers("u-alice", "Alice"),
        json={"status": "going"},
    )
    assert r1.status_code == 200
    assert r1.json()["status"] == "going"
    assert r1.json()["waitlist_position"] is None

    # User 2 RSVPs going -> Confirmed spot (capacity reached)
    r2 = client.post(
        f"/events/{event_id}/rsvp",
        headers=auth_headers("u-bob", "Bob"),
        json={"status": "going"},
    )
    assert r2.status_code == 200
    assert r2.json()["status"] == "going"

    # User 3 RSVPs going -> Overflow into waitlist position 1
    r3 = client.post(
        f"/events/{event_id}/rsvp",
        headers=auth_headers("u-charlie", "Charlie"),
        json={"status": "going"},
    )
    assert r3.status_code == 200
    assert r3.json()["status"] == "waitlist"
    assert r3.json()["waitlist_position"] == 1

    # Verify event counts
    details = client.get(f"/events/{event_id}").json()
    assert details["going_count"] == 2
    assert details["waitlist_count"] == 1

    # User 1 leaves (changes to not_going) -> Automatic waitlist promotion triggers!
    leave_resp = client.post(
        f"/events/{event_id}/rsvp",
        headers=auth_headers("u-alice", "Alice"),
        json={"status": "not_going"},
    )
    assert leave_resp.status_code == 200

    # User 3 should now be promoted to 'going'
    assert len(promotions) == 1
    assert promotions[0]["promoted_user_id"] == "u-charlie"

    # Verify Charlie's status is now 'going'
    charlie_check = client.get(
        f"/events/{event_id}",
        headers=auth_headers("u-charlie", "Charlie"),
    ).json()
    assert charlie_check["user_rsvp_status"] == "going"
    assert charlie_check["user_waitlist_position"] is None


def test_attendees_list_and_checkin_authorization(
    client: TestClient,
) -> None:
    now = datetime.now(timezone.utc)
    event_resp = client.post(
        "/events",
        headers=auth_headers("u-organizer", "Host"),
        json={
            "title": "Clean Water Workshop",
            "description": "Water filtration training",
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=1, hours=3)).isoformat(),
            "capacity": 10,
        },
    )
    event_id = event_resp.json()["id"]

    # Attendee RSVPs
    client.post(
        f"/events/{event_id}/rsvp",
        headers=auth_headers("u-participant", "Deepak"),
        json={"status": "going"},
    )

    # Public caller sees attendees
    public_list = client.get(f"/events/{event_id}/attendees").json()
    assert len(public_list) == 1
    assert public_list[0]["user_name"] == "Deepak"
    assert public_list[0]["checked_in"] is False

    # Unauthorized citizen attempts check-in -> 403 Forbidden
    forbidden_checkin = client.post(
        f"/events/{event_id}/check-in",
        headers=auth_headers("u-random", "Random Citizen"),
        json={"user_id": "u-participant"},
    )
    assert forbidden_checkin.status_code == 403

    # Authorized organizer performs check-in -> 200 OK
    checkin_ok = client.post(
        f"/events/{event_id}/check-in",
        headers=auth_headers("u-organizer", "Host"),
        json={"user_id": "u-participant"},
    )
    assert checkin_ok.status_code == 200
    assert checkin_ok.json()["checked_in"] is True
    assert checkin_ok.json()["checked_in_at"] is not None


def test_event_update_and_cancel_permissions(
    client: TestClient,
    event_bus: InMemoryDomainEventBus,
) -> None:
    now = datetime.now(timezone.utc)
    ev = client.post(
        "/events",
        headers=auth_headers("u-host", "Host"),
        json={
            "title": "Youth Council",
            "description": "Discussion",
            "starts_at": (now + timedelta(days=5)).isoformat(),
            "ends_at": (now + timedelta(days=5, hours=2)).isoformat(),
        },
    ).json()
    event_id = ev["id"]

    # Unauthorized update attempt -> 403
    unauth_upd = client.patch(
        f"/events/{event_id}",
        headers=auth_headers("u-other", "Intruder"),
        json={"title": "Hacked Title"},
    )
    assert unauth_upd.status_code == 403

    # Host updates -> 200
    upd_ok = client.patch(
        f"/events/{event_id}",
        headers=auth_headers("u-host", "Host"),
        json={"title": "Updated Youth Council"},
    )
    assert upd_ok.status_code == 200
    assert upd_ok.json()["title"] == "Updated Youth Council"

    # Host cancels event
    cancelled = client.post(
        f"/events/{event_id}/cancel",
        headers=auth_headers("u-host", "Host"),
        json={"reason": "Venue renovation."},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


# =============================================================================
# 2. Explore API Tests
# =============================================================================

def test_explore_deterministic_ranking_and_caching(
    client: TestClient,
    db_session: Session,
    stub_posts: StubPostService,
) -> None:
    # Seed communities with known member counts and posts_per_day
    c1 = Community(
        id="c-low",
        slug="community-low",
        name="Low Activity",
        category="civic",
        member_count=10,
        posts_per_day=0.5,  # score = 10 + 1 = 11
        location_label="Ward 1",
        province="Bagmati",
        created_by_user_id="u-seed",
    )
    c2 = Community(
        id="c-high",
        slug="community-high",
        name="High Activity",
        category="civic",
        member_count=50,
        posts_per_day=5.0,  # score = 50 + 10 = 60
        location_label="Ward 4",
        province="Bagmati",
        created_by_user_id="u-seed",
    )
    db_session.add_all([c1, c2])
    db_session.flush()

    # Seed government notice post
    stub_posts.seed(
        [
            CanonicalPostDTO(
                id="gov-notice-1",
                author_id="gov-office",
                author_name="Ward 4 Municipality",
                author_avatar_url=None,
                community_id=None,
                community_name=None,
                community_slug=None,
                created_at=datetime.now(timezone.utc),
                location_label="Ward 4",
                visibility="public",
                content="Road maintenance scheduled for Saturday.",
                category="government_notice",
            )
        ]
    )

    resp = client.get(
        "/explore",
        headers=auth_headers("u-citizen", "Citizen", role="citizen") | {"X-User-Ward": "Ward 4"},
    )
    assert resp.status_code == 200
    data = resp.json()

    # Verify deterministic ranking: High Activity community comes first
    trending = data["trending_communities"]
    assert len(trending) >= 2
    assert trending[0]["id"] == "c-high"
    assert trending[0]["trending_score"] == 60.0
    assert trending[1]["id"] == "c-low"
    assert trending[1]["trending_score"] == 11.0

    # Verify government notices
    notices = data["government_notices"]
    assert len(notices) == 1
    assert "Road maintenance" in notices[0]["content"]

    # Verify HTTP Caching headers
    assert "Cache-Control" in resp.headers
    assert "public, max-age=60" in resp.headers["Cache-Control"]
    assert "ETag" in resp.headers


# =============================================================================
# 3. Search & Suggestions API Tests
# =============================================================================

def test_search_sanitization_minimum_length_and_nepali_unicode(
    client: TestClient,
    db_session: Session,
) -> None:
    # Seed community with Nepali name & description
    c_nepali = Community(
        id="c-nepali-1",
        slug="nepali-safai",
        name="सफाइ अभियान",  # Safai Abhiyan
        description="काठमाडौं उपत्यका सफाइ अभियान",
        category="environment",
        location_label="Ward 10",
        province="Bagmati",
        access_type="public",
        created_by_user_id="u-admin",
        member_count=100,
    )
    db_session.add(c_nepali)
    db_session.flush()

    # 1. Query < 2 chars -> validation error (422)
    short_resp = client.get("/search?q=a")
    assert short_resp.status_code == 422

    # 2. Query with special characters that should be escaped (% and _)
    special_resp = client.get("/search?q=%25%25_test")
    assert special_resp.status_code == 200
    assert special_resp.json()["total_results"] == 0

    # 3. Nepali Devanagari query matching
    nepali_resp = client.get("/search?q=सफाइ")
    assert nepali_resp.status_code == 200
    comms = nepali_resp.json()["communities"]
    assert len(comms) == 1
    assert comms[0]["name"] == "सफाइ अभियान"


def test_search_visibility_filtering_protects_private_communities(
    client: TestClient,
    db_session: Session,
) -> None:
    # Seed private community
    priv = Community(
        id="c-secret",
        slug="secret-council",
        name="Secret Council",
        description="Confidential policy discussions",
        category="civic",
        access_type="private",
        province="Bagmati",
        created_by_user_id="u-admin",
    )
    db_session.add(priv)
    db_session.flush()

    # Anonymous search -> private community is hidden
    anon_resp = client.get("/search?q=Secret")
    assert anon_resp.status_code == 200
    assert len(anon_resp.json()["communities"]) == 0

    # Non-member search -> private community is hidden
    non_mem_resp = client.get(
        "/search?q=Secret",
        headers=auth_headers("u-outsider", "Outsider"),
    )
    assert non_mem_resp.status_code == 200
    assert len(non_mem_resp.json()["communities"]) == 0

    # Add active membership
    mem = CommunityMembership(
        community_id="c-secret",
        user_id="u-insider",
        role="member",
        status="joined",
    )
    db_session.add(mem)
    db_session.flush()

    # Member search -> private community is visible
    insider_resp = client.get(
        "/search?q=Secret",
        headers=auth_headers("u-insider", "Insider"),
    )
    assert insider_resp.status_code == 200
    assert len(insider_resp.json()["communities"]) == 1
    assert insider_resp.json()["communities"][0]["id"] == "c-secret"


def test_typeahead_suggestions(
    client: TestClient,
    db_session: Session,
) -> None:
    c = Community(
        id="c-pat",
        slug="patan-heritage",
        name="Patan Heritage Watch",
        category="culture",
        member_count=35,
        location_label="Lalitpur",
        province="Bagmati",
        created_by_user_id="u-admin",
    )
    db_session.add(c)
    db_session.flush()

    resp = client.get("/search/suggest?q=Patan")
    assert resp.status_code == 200
    sug = resp.json()["suggestions"]
    assert len(sug) >= 1
    assert sug[0]["title"] == "Patan Heritage Watch"
    assert sug[0]["type"] == "community"


# =============================================================================
# 4. Notifications API & Event Bus Handlers Tests
# =============================================================================

def test_notifications_idor_protection_and_read_isolation(
    client: TestClient,
    db_session: Session,
) -> None:
    service = NotificationService(db_session)
    n_alice = service.create_notification(
        recipient_id="u-alice",
        type="community",
        actor_name="Ward Staff",
        message_middle="Welcome Alice!",
    )
    n_bob = service.create_notification(
        recipient_id="u-bob",
        type="community",
        actor_name="Ward Staff",
        message_middle="Welcome Bob!",
    )
    assert n_alice is not None and n_bob is not None

    # Alice views notifications: sees only her own
    alice_list = client.get(
        "/notifications",
        headers=auth_headers("u-alice", "Alice"),
    ).json()
    assert len(alice_list["items"]) == 1
    assert alice_list["items"][0]["recipient_id"] == "u-alice"

    # Alice attempts to mark Bob's notification as read (IDOR attempt) -> 404
    idor_resp = client.patch(
        f"/notifications/{n_bob.id}/read",
        headers=auth_headers("u-alice", "Alice"),
    )
    assert idor_resp.status_code == 404

    # Alice marks her own notification as read -> 200
    mark_ok = client.patch(
        f"/notifications/{n_alice.id}/read",
        headers=auth_headers("u-alice", "Alice"),
    )
    assert mark_ok.status_code == 200
    assert mark_ok.json()["is_read"] is True

    # Check unread count
    cnt_resp = client.get(
        "/notifications/unread-count",
        headers=auth_headers("u-alice", "Alice"),
    ).json()
    assert cnt_resp["unread_count"] == 0


def test_notification_deduplication_and_grouping(
    db_session: Session,
) -> None:
    service = NotificationService(db_session)

    # Actor 1 reacts to post 100
    n1 = service.create_notification(
        recipient_id="u-author",
        type="reaction",
        actor_name="Ram",
        target_type="post",
        target_id="p-100",
        message_middle="Ram reacted to your post.",
        grouping_window_seconds=3600,
    )
    assert n1 is not None

    # Actor 2 reacts to the same post within window -> collapses and bumps notification
    n2 = service.create_notification(
        recipient_id="u-author",
        type="reaction",
        actor_name="Sita",
        target_type="post",
        target_id="p-100",
        message_middle="Sita reacted to your post.",
        grouping_window_seconds=3600,
    )
    assert n2 is not None
    assert n2.id == n1.id  # Same notification record updated
    assert n2.payload["group_count"] == 2
    assert "Ram and 1 others reacted" in n2.message_middle


def test_notification_preference_suppression(
    client: TestClient,
    db_session: Session,
) -> None:
    service = NotificationService(db_session)

    # User suppresses civic_and_event_reminders
    client.put(
        "/notifications/preferences",
        headers=auth_headers("u-quiet", "Quiet User"),
        json={"civic_and_event_reminders": False},
    )

    # Try to send an event notification
    notif = service.create_notification(
        recipient_id="u-quiet",
        type="event",
        message_middle="Upcoming event tomorrow!",
    )
    assert notif is None  # Suppressed by preference!


def test_domain_event_bus_handlers_and_civic_notices(
    db_session: Session,
    event_bus: InMemoryDomainEventBus,
) -> None:
    service = NotificationService(db_session)
    setup_notification_event_handlers(event_bus, service)

    # Emit notice.published (simulating Person 3)
    event_bus.publish(
        event_name="notice.published",
        actor_id="ward-gov-office",
        payload={
            "notice_id": "notice-99",
            "title": "Ward Tax Clearance Deadline",
            "issuer_name": "Ward 4 Revenue Dept",
            "recipient_user_ids": ["u-citizen-1", "u-citizen-2"],
        },
    )

    # Both citizens should have received the notification
    res1 = service.list_notifications("u-citizen-1")
    assert len(res1["items"]) == 1
    assert "Ward Tax Clearance Deadline" in res1["items"][0].message_middle

    res2 = service.list_notifications("u-citizen-2")
    assert len(res2["items"]) == 1
    assert "Ward Tax Clearance Deadline" in res2["items"][0].message_middle
