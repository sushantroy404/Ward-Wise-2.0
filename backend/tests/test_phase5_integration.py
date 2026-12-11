"""Phase 5 Integration Tests:
Verifies cross-domain interactions:
1. community.joined -> notification created for community owner/admin.
2. Event RSVP waitlist promotion -> notification created for promoted citizen.
3. Search returns only items visible to the viewer (private communities / restricted events hidden from outsiders).
4. Full API endpoint tests for /events, /notifications, and /search.
"""

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend.app.core.events import event_bus
from backend.app.modules.communities.models import CommunityVisibility
from backend.app.modules.communities.schemas import CommunityCreate
from backend.app.modules.communities.service import CommunityService
from backend.app.modules.events.models import EventStatus, EventVisibility, RSVPStatus
from backend.app.modules.events.schemas import EventCreate, RSVPCreate
from backend.app.modules.events.service import EventService
from backend.app.modules.notifications.models import NotificationType
from backend.app.modules.notifications.service import NotificationEventSubscriber, NotificationService
from backend.app.modules.search.service import SearchService
from backend.app.models.user import User, UserRole


@pytest.mark.asyncio
async def test_integration_community_joined_to_notification(db_session: AsyncSession):
    """Test 1: community.joined -> notification created for community owner."""
    subscriber = NotificationEventSubscriber(
        session_factory=lambda: db_session,
        bus=event_bus,
    )
    subscriber.register_listeners()

    # 1. Create owner and joiner users
    owner = User(
        id=str(uuid.uuid4()),
        email="owner@wardwise.np",
        username="comm_owner",
        full_name="Community Owner",
        hashed_password="pw",
        role=UserRole.CITIZEN,
        ward_number=4,
        municipality="Dhulikhel",
    )
    joiner = User(
        id=str(uuid.uuid4()),
        email="joiner@wardwise.np",
        username="comm_joiner",
        full_name="Community Joiner",
        hashed_password="pw",
        role=UserRole.CITIZEN,
        ward_number=4,
        municipality="Dhulikhel",
    )
    db_session.add_all([owner, joiner])
    await db_session.flush()

    comm_service = CommunityService(db_session)
    comm = await comm_service.create_community(
        creator=owner,
        payload=CommunityCreate(
            name="Clean Dhulikhel Movement",
            description="Dedicated to keeping ward 4 clean and green",
            visibility=CommunityVisibility.PUBLIC,
            ward_number=4,
        ),
    )

    # 2. Joiner joins the public community
    membership = await comm_service.join_community(joiner, comm.id)
    assert membership.status.value == "active"

    # Emit community.joined event (as the API or service does)
    await event_bus.emit(
        "community.joined",
        {
            "community_id": comm.id,
            "community_name": comm.name,
            "user_id": joiner.id,
            "user_name": joiner.full_name,
            "owner_id": owner.id,
        },
    )

    # 3. Verify owner received a notification
    notif_service = NotificationService(db_session)
    notifs, _ = await notif_service.list_notifications(recipient_id=owner.id)
    assert len(notifs) >= 1
    found = any(n.type == NotificationType.COMMUNITY_INVITE or "Clean Dhulikhel" in str(n.payload) for n in notifs)
    assert found


@pytest.mark.asyncio
async def test_integration_event_waitlist_promotion_to_notification(db_session: AsyncSession):
    """Test 2: Event capacity filled -> waitlist -> cancellation promotes attendee -> notification."""
    subscriber = NotificationEventSubscriber(
        session_factory=lambda: db_session,
        bus=event_bus,
    )
    subscriber.register_listeners()

    organizer = User(
        id=str(uuid.uuid4()),
        email="org@wardwise.np",
        username="event_organizer",
        full_name="Event Organizer",
        hashed_password="pw",
        role=UserRole.CITIZEN,
        ward_number=4,
        municipality="Dhulikhel",
    )
    user_a = User(
        id=str(uuid.uuid4()),
        email="usera@wardwise.np",
        username="user_a",
        full_name="User Alpha",
        hashed_password="pw",
        role=UserRole.CITIZEN,
    )
    user_b = User(
        id=str(uuid.uuid4()),
        email="userb@wardwise.np",
        username="user_b",
        full_name="User Beta",
        hashed_password="pw",
        role=UserRole.CITIZEN,
    )
    db_session.add_all([organizer, user_a, user_b])
    await db_session.flush()

    event_service = EventService(db_session)
    now = datetime.now(timezone.utc)
    event = await event_service.create_event(
        organizer=organizer,
        payload=EventCreate(
            title="Solar Panel Workshop",
            description="Limited seats workshop on home solar",
            starts_at=now + timedelta(days=2),
            ends_at=now + timedelta(days=2, hours=2),
            location="Ward Office Hall",
            ward_number=4,
            capacity=1,  # Only 1 seat!
            visibility=EventVisibility.PUBLIC,
        ),
    )

    # User A RSVPs -> gets GOING
    rsvp_a = await event_service.rsvp_event(
        user=user_a,
        event_id=event.id,
        payload=RSVPCreate(status=RSVPStatus.GOING),
    )
    assert rsvp_a.status == RSVPStatus.GOING

    # User B RSVPs -> waitlisted because capacity=1 is full
    rsvp_b = await event_service.rsvp_event(
        user=user_b,
        event_id=event.id,
        payload=RSVPCreate(status=RSVPStatus.GOING),
    )
    assert rsvp_b.status == RSVPStatus.WAITLIST

    # User A changes mind to NOT_GOING -> triggers auto-promotion of User B
    await event_service.rsvp_event(
        user=user_a,
        event_id=event.id,
        payload=RSVPCreate(status=RSVPStatus.NOT_GOING),
    )

    # User B should now be promoted to GOING
    updated_rsvp_b = await event_service.repo.get_rsvp(event.id, user_b.id)
    assert updated_rsvp_b.status == RSVPStatus.GOING

    # Verify notification received by User B
    notif_service = NotificationService(db_session)
    notifs, _ = await notif_service.list_notifications(recipient_id=user_b.id)
    assert len(notifs) >= 1
    assert any(n.type == NotificationType.EVENT_WAITLIST_PROMOTED for n in notifs)


@pytest.mark.asyncio
async def test_integration_search_visibility_filtering(db_session: AsyncSession):
    """Test 3: Search returns only items visible to the viewer."""
    owner = User(
        id=str(uuid.uuid4()),
        email="searchowner@wardwise.np",
        username="search_owner",
        full_name="Search Owner",
        hashed_password="pw",
        role=UserRole.CITIZEN,
        ward_number=4,
        municipality="Dhulikhel",
    )
    stranger = User(
        id=str(uuid.uuid4()),
        email="stranger@wardwise.np",
        username="search_stranger",
        full_name="Search Stranger",
        hashed_password="pw",
        role=UserRole.CITIZEN,
        ward_number=1,
        municipality="Dhulikhel",
    )
    db_session.add_all([owner, stranger])
    await db_session.flush()

    comm_service = CommunityService(db_session)
    event_service = EventService(db_session)
    search_service = SearchService(db_session, comm_service, event_service)

    # Public community
    public_comm = await comm_service.create_community(
        creator=owner,
        payload=CommunityCreate(
            name="Public Dhulikhel Heritage",
            description="Open to everyone interested in cultural preservation.",
            visibility=CommunityVisibility.PUBLIC,
            ward_number=4,
        ),
    )

    # Private community
    private_comm = await comm_service.create_community(
        creator=owner,
        payload=CommunityCreate(
            name="Secret Dhulikhel Committee",
            description="Strictly private committee for organizers only.",
            visibility=CommunityVisibility.PRIVATE,
            ward_number=4,
        ),
    )

    # Public Event
    now = datetime.now(timezone.utc)
    public_event = await event_service.create_event(
        organizer=owner,
        payload=EventCreate(
            title="Public Heritage Walk",
            description="Join us for a morning walk around historic sites.",
            starts_at=now + timedelta(days=5),
            ends_at=now + timedelta(days=5, hours=2),
            location="Dhulikhel Square",
            ward_number=4,
            visibility=EventVisibility.PUBLIC,
        ),
    )

    # Draft Event (unpublished)
    draft_event = await event_service.create_event(
        organizer=owner,
        payload=EventCreate(
            title="Secret Draft Planning Session",
            description="Unpublished internal draft session.",
            starts_at=now + timedelta(days=6),
            ends_at=now + timedelta(days=6, hours=1),
            location="Private Room",
            ward_number=4,
            visibility=EventVisibility.PUBLIC,
        ),
    )
    # Put draft_event into DRAFT status
    draft_event_model = await event_service.repo.get_by_id(draft_event.id)
    draft_event_model.status = EventStatus.DRAFT
    await db_session.flush()

    # Stranger searches "Secret"
    stranger_res = await search_service.search("Secret", viewer=stranger)
    # Private community should NOT appear for non-member stranger
    comm_names = [c.name for c in stranger_res.communities]
    assert "Secret Dhulikhel Committee" not in comm_names
    # Draft event should NOT appear in search results
    event_titles = [e.title for e in stranger_res.events]
    assert "Secret Draft Planning Session" not in event_titles

    # Stranger searches "Heritage"
    stranger_heritage = await search_service.search("Heritage", viewer=stranger)
    assert len(stranger_heritage.communities) >= 1
    assert "Public Dhulikhel Heritage" in [c.name for c in stranger_heritage.communities]
    assert len(stranger_heritage.events) >= 1
    assert "Public Heritage Walk" in [e.title for e in stranger_heritage.events]

    # Owner searches "Secret" -> can see own private community
    owner_res = await search_service.search("Secret", viewer=owner)
    assert any("Secret Dhulikhel Committee" in c.name for c in owner_res.communities)


@pytest.mark.asyncio
async def test_events_api_endpoints(client: AsyncClient, citizen_headers: dict):
    """Test full HTTP endpoints for Events API."""
    now = datetime.now(timezone.utc)
    event_payload = {
        "title": "Ward 4 Tree Plantation Day",
        "description": "Planting indigenous saplings along the ridge.",
        "starts_at": (now + timedelta(days=7)).isoformat(),
        "ends_at": (now + timedelta(days=7, hours=4)).isoformat(),
        "location": "Ridge View Point, Ward 4",
        "ward_number": 4,
        "municipality": "Dhulikhel",
        "capacity": 50,
        "visibility": "public",
    }

    # 1. POST /api/v1/events
    create_res = await client.post("/api/v1/events", json=event_payload, headers=citizen_headers)
    assert create_res.status_code == 201, create_res.text
    event_data = create_res.json()
    event_id = event_data["id"]
    assert event_data["title"] == event_payload["title"]

    # 2. GET /api/v1/events/{id}
    get_res = await client.get(f"/api/v1/events/{event_id}", headers=citizen_headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == event_id

    # 3. GET /api/v1/events (list)
    list_res = await client.get("/api/v1/events", headers=citizen_headers)
    assert list_res.status_code == 200
    assert any(e["id"] == event_id for e in list_res.json())

    # 4. POST /api/v1/events/{id}/rsvps
    rsvp_res = await client.post(
        f"/api/v1/events/{event_id}/rsvps",
        json={"status": "going"},
        headers=citizen_headers,
    )
    assert rsvp_res.status_code == 200
    assert rsvp_res.json()["status"] == "going"


@pytest.mark.asyncio
async def test_notifications_api_endpoints(client: AsyncClient, citizen_headers: dict, db_session: AsyncSession):
    """Test full HTTP endpoints for Notifications API."""
    # 1. GET /api/v1/notifications
    list_res = await client.get("/api/v1/notifications", headers=citizen_headers)
    assert list_res.status_code == 200
    assert isinstance(list_res.json(), list)

    # 2. GET /api/v1/notifications/unread-count
    count_res = await client.get("/api/v1/notifications/unread-count", headers=citizen_headers)
    assert count_res.status_code == 200
    assert "unread_count" in count_res.json()

    # 3. GET /api/v1/notifications/preferences
    pref_res = await client.get("/api/v1/notifications/preferences", headers=citizen_headers)
    assert pref_res.status_code == 200
    assert pref_res.json()["email_enabled"] is True

    # 4. PUT /api/v1/notifications/preferences
    update_pref = await client.put(
        "/api/v1/notifications/preferences",
        json={"email_enabled": False, "event_reminders": True},
        headers=citizen_headers,
    )
    assert update_pref.status_code == 200
    assert update_pref.json()["email_enabled"] is False

    # 5. POST /api/v1/notifications/read-all
    read_all = await client.post("/api/v1/notifications/read-all", headers=citizen_headers)
    assert read_all.status_code == 200
    assert "marked_count" in read_all.json()


@pytest.mark.asyncio
async def test_search_api_endpoints(client: AsyncClient, citizen_headers: dict):
    """Test full HTTP endpoints for Search API."""
    # 1. GET /api/v1/search?q=Dhulikhel
    res = await client.get("/api/v1/search?q=Dhulikhel", headers=citizen_headers)
    assert res.status_code == 200
    body = res.json()
    assert "query" in body
    assert body["query"] == "Dhulikhel"
    assert "communities" in body
    assert "events" in body

    # 2. GET /api/v1/search/suggest?q=Dhu
    suggest_res = await client.get("/api/v1/search/suggest?q=Dhu", headers=citizen_headers)
    assert suggest_res.status_code == 200
    assert isinstance(suggest_res.json(), list)
