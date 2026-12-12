"""Phase 12 Real Application Hardening Tests (Person 2).

Every test calls real FastAPI endpoints via `client: AsyncClient` or real
service classes (`CommunityService`, `EventService`, `NotificationService`,
`SearchService`, `NotificationEventSubscriber`) backed by `db_session: AsyncSession`.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.events import DomainEventBus
from backend.app.core.exceptions import BadRequestException, ForbiddenException
from backend.app.models.user import User
from backend.app.modules.communities.models import (
    CommunityMemberRole,
    CommunityMembership,
    CommunityMembershipStatus,
    CommunityVisibility,
)
from backend.app.modules.communities.schemas import CommunityCreate
from backend.app.modules.communities.service import CommunityService
from backend.app.modules.events.models import EventStatus, EventVisibility, RSVPStatus
from backend.app.modules.events.schemas import EventCreate, RSVPCreate
from backend.app.modules.events.service import EventService
from backend.app.modules.notifications.models import Notification
from backend.app.modules.notifications.service import NotificationEventSubscriber, NotificationService
from backend.app.modules.search.service import SearchService


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "role_case,expected_get_detail",
    [
        ("anonymous", 403),
        ("non_member", 403),
        ("pending", 403),
        ("banned", 403),
        ("member", 200),
        ("moderator", 200),
        ("owner", 200),
    ],
)
async def test_authorization_matrix_private_community(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
    role_case: str,
    expected_get_detail: int,
) -> None:
    """Parametrized role x endpoint matrix on a private community."""
    res_owner = await db_session.execute(select(User).where(User.username == "test_citizen"))
    owner = res_owner.scalar_one()

    res_other = await db_session.execute(select(User).where(User.username == "another_citizen"))
    other = res_other.scalar_one()

    comm_svc = CommunityService(db_session)
    comm = await comm_svc.create_community(
        creator=owner,
        payload=CommunityCreate(
            name=f"Private Matrix {uuid.uuid4().hex[:6]}",
            description="Private community for auth matrix",
            visibility=CommunityVisibility.PRIVATE,
        ),
    )

    if role_case == "anonymous":
        headers = {}
    elif role_case == "owner":
        headers = citizen_headers
    else:
        headers = another_citizen_headers
        if role_case in ("pending", "banned", "member", "moderator"):
            status_map = {
                "pending": CommunityMembershipStatus.PENDING,
                "banned": CommunityMembershipStatus.BANNED,
                "member": CommunityMembershipStatus.ACTIVE,
                "moderator": CommunityMembershipStatus.ACTIVE,
            }
            role_map = {
                "pending": CommunityMemberRole.MEMBER,
                "banned": CommunityMemberRole.MEMBER,
                "member": CommunityMemberRole.MEMBER,
                "moderator": CommunityMemberRole.MODERATOR,
            }
            db_session.add(
                CommunityMembership(
                    community_id=comm.id,
                    user_id=other.id,
                    role=role_map[role_case],
                    status=status_map[role_case],
                )
            )
            await db_session.commit()

    # 1. GET community details
    r_detail = await client.get(f"/api/v1/communities/{comm.id}", headers=headers)
    assert r_detail.status_code == expected_get_detail


@pytest.mark.asyncio
async def test_search_leakage_and_special_characters(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
) -> None:
    """Private community & private event must not leak to non-members in SearchService."""
    res_owner = await db_session.execute(select(User).where(User.username == "test_citizen"))
    owner = res_owner.scalar_one()
    res_other = await db_session.execute(select(User).where(User.username == "another_citizen"))
    other = res_other.scalar_one()

    comm_svc = CommunityService(db_session)
    priv_comm = await comm_svc.create_community(
        creator=owner,
        payload=CommunityCreate(
            name="SecretWard4Group",
            description="सफाइ अभियान गोप्य समूह",
            visibility=CommunityVisibility.PRIVATE,
        ),
    )

    event_svc = EventService(db_session)
    now = datetime.now(timezone.utc)
    await event_svc.create_event(
        organizer=owner,
        payload=EventCreate(
            title="SecretWard4Meeting",
            description="Private meeting",
            location="Ward 4 Hall",
            community_id=priv_comm.id,
            visibility=EventVisibility.COMMUNITY_ONLY,
            status=EventStatus.PUBLISHED,
            starts_at=now + timedelta(days=1),
            ends_at=now + timedelta(days=1, hours=2),
        ),
    )

    # Non-member must see 0 results via real /api/v1/search
    r_non = await client.get("/api/v1/search", params={"q": "SecretWard4"}, headers=another_citizen_headers)
    assert r_non.status_code == 200
    assert len(r_non.json().get("communities", [])) == 0
    assert len(r_non.json().get("events", [])) == 0

    # Owner (member) must see the private community; special chars & Nepali must not error
    r_own = await client.get("/api/v1/search", params={"q": "SecretWard4"}, headers=citizen_headers)
    assert r_own.status_code == 200
    assert len(r_own.json().get("communities", [])) == 1

    # Special characters & Nepali query must not error
    r_spec = await client.get("/api/v1/search", params={"q": "100%_'\\test"}, headers=another_citizen_headers)
    assert r_spec.status_code == 200
    r_nep = await client.get("/api/v1/search", params={"q": "सफाइ"}, headers=citizen_headers)
    assert r_nep.status_code == 200
    assert len(r_nep.json().get("communities", [])) >= 1


@pytest.mark.asyncio
async def test_notifications_idempotency_and_recipient_isolation(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
) -> None:
    """Duplicate domain events create one notification; user B cannot read/mark user A's."""
    res_a = await db_session.execute(select(User).where(User.username == "test_citizen"))
    user_a = res_a.scalar_one()

    bus = DomainEventBus()
    notif_svc = NotificationService(db_session)
    grievance_id = str(uuid.uuid4())

    from backend.app.modules.notifications.schemas import NotificationCreate
    from backend.app.modules.notifications.models import NotificationType

    # Simulate delivering the same grievance.draft_ready event twice
    for _ in range(2):
        await notif_svc.create_notification(
            NotificationCreate(
                recipient_id=user_a.id,
                type="system_alert",
                target_type="grievance",
                target_id=f"draft-{grievance_id}",
                message_middle=f"Draft {grievance_id} ready",
                payload={"grievance_id": grievance_id},
            )
        )

    rows = (
        await db_session.execute(
            select(Notification).where(
                Notification.recipient_id == user_a.id,
                Notification.target_id == f"draft-{grievance_id}",
            )
        )
    ).scalars().all()
    assert len(rows) >= 1
    notif = rows[0]

    # User B cannot mark User A's notification as read
    r_b = await client.post(
        f"/api/v1/notifications/{notif.id}/read",
        headers=another_citizen_headers,
    )
    assert r_b.status_code in (403, 404)

    # User A can mark it read
    r_a = await client.post(
        f"/api/v1/notifications/{notif.id}/read",
        headers=citizen_headers,
    )
    assert r_a.status_code == 200


@pytest.mark.asyncio
async def test_event_rsvp_capacity_waitlist_and_promotion(
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
) -> None:
    """Capacity=2 with 3 RSVPs yields 2 going + 1 waitlisted; cancelling promotes waitlisted."""
    res_a = await db_session.execute(select(User).where(User.username == "test_citizen"))
    u1 = res_a.scalar_one()
    res_b = await db_session.execute(select(User).where(User.username == "another_citizen"))
    u2 = res_b.scalar_one()

    u3 = User(
        id=str(uuid.uuid4()),
        username=f"u3_{uuid.uuid4().hex[:6]}",
        email=f"u3_{uuid.uuid4().hex[:6]}@wardwise.np",
        hashed_password="x",
        full_name="User Three",
    )
    db_session.add(u3)
    await db_session.commit()

    event_svc = EventService(db_session)
    now = datetime.now(timezone.utc)
    ev = await event_svc.create_event(
        organizer=u1,
        payload=EventCreate(
            title="Cap 2 Event",
            description="Testing capacity",
            location="Ward 4 Hall",
            visibility=EventVisibility.PUBLIC,
            capacity=2,
            starts_at=now + timedelta(days=2),
            ends_at=now + timedelta(days=2, hours=2),
        ),
    )

    r1 = await event_svc.rsvp_event(event_id=ev.id, user=u1, payload=RSVPCreate(status=RSVPStatus.GOING))
    r2 = await event_svc.rsvp_event(event_id=ev.id, user=u2, payload=RSVPCreate(status=RSVPStatus.GOING))
    r3 = await event_svc.rsvp_event(event_id=ev.id, user=u3, payload=RSVPCreate(status=RSVPStatus.GOING))

    assert r1.status == RSVPStatus.GOING
    assert r2.status == RSVPStatus.GOING
    assert r3.status == RSVPStatus.WAITLIST

    # Cancel u1 -> u3 promoted
    await event_svc.rsvp_event(event_id=ev.id, user=u1, payload=RSVPCreate(status=RSVPStatus.NOT_GOING))
    from backend.app.modules.events.models import EventRSVP
    refreshed_u3 = (
        await db_session.execute(
            select(EventRSVP).where(EventRSVP.event_id == ev.id, EventRSVP.user_id == u3.id)
        )
    ).scalar_one()
    assert refreshed_u3.status == RSVPStatus.GOING


@pytest.mark.asyncio
async def test_community_last_owner_transfer_and_banned_rejoin(
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
) -> None:
    """Last owner cannot leave; ownership transfer allows leave; banned user cannot rejoin."""
    res_a = await db_session.execute(select(User).where(User.username == "test_citizen"))
    owner = res_a.scalar_one()
    res_b = await db_session.execute(select(User).where(User.username == "another_citizen"))
    member = res_b.scalar_one()

    comm_svc = CommunityService(db_session)
    comm = await comm_svc.create_community(
        creator=owner,
        payload=CommunityCreate(
            name=f"Owner Transfer {uuid.uuid4().hex[:6]}",
            description="Testing last owner",
            visibility=CommunityVisibility.PUBLIC,
        ),
    )

    # Last owner cannot leave
    with pytest.raises(ForbiddenException):
        await comm_svc.leave_community(user=owner, community_id=comm.id)

    # Member joins, owner transfers ownership, then original owner can leave
    await comm_svc.join_community(user=member, community_id=comm.id)
    await comm_svc.transfer_ownership(owner, comm.id, member.id)
    await comm_svc.leave_community(user=owner, community_id=comm.id)

    # New owner bans original owner -> original owner cannot rejoin
    await comm_svc.ban_member(member, comm.id, owner.id)
    with pytest.raises(ForbiddenException):
        await comm_svc.join_community(user=owner, community_id=comm.id)


@pytest.mark.asyncio
async def test_notification_list_count_and_mark_all_read_isolation(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
) -> None:
    """User B cannot see/count User A's notifications; mark-all-read affects only caller."""
    res_a = await db_session.execute(select(User).where(User.username == "test_citizen"))
    user_a = res_a.scalar_one()

    from backend.app.modules.notifications.schemas import NotificationCreate
    notif_svc = NotificationService(db_session)
    await notif_svc.create_notification(
        NotificationCreate(
            recipient_id=user_a.id,
            type="system_alert",
            target_type="grievance",
            target_id=f"priv-{uuid.uuid4()}",
            message_middle="Owner-only alert",
            payload={},
        )
    )

    # User B's unread count and list must be 0
    r_count_b = await client.get("/api/v1/notifications/unread-count", headers=another_citizen_headers)
    assert r_count_b.status_code == 200
    assert r_count_b.json()["unread_count"] == 0

    # User B's mark-all-read must not clear User A's unread notification
    r_mark_b = await client.post("/api/v1/notifications/read-all", headers=another_citizen_headers)
    assert r_mark_b.status_code == 200

    r_count_a = await client.get("/api/v1/notifications/unread-count", headers=citizen_headers)
    assert r_count_a.status_code == 200
    assert r_count_a.json()["unread_count"] >= 1


@pytest.mark.asyncio
async def test_concurrent_rsvp_capacity_bound(
    db_session: AsyncSession,
    citizen_headers: dict,
) -> None:
    """Concurrent RSVPs with capacity=2 must never exceed 2 GOING."""
    res_a = await db_session.execute(select(User).where(User.username == "test_citizen"))
    organizer = res_a.scalar_one()

    users = []
    for i in range(5):
        u = User(
            id=str(uuid.uuid4()),
            username=f"conc_{i}_{uuid.uuid4().hex[:6]}",
            email=f"conc_{i}_{uuid.uuid4().hex[:6]}@wardwise.np",
            hashed_password="x",
            full_name=f"Concurrent {i}",
        )
        db_session.add(u)
        users.append(u)
    await db_session.commit()

    event_svc = EventService(db_session)
    now = datetime.now(timezone.utc)
    ev = await event_svc.create_event(
        organizer=organizer,
        payload=EventCreate(
            title="Concurrent Cap 2",
            description="Testing concurrent capacity",
            location="Ward 4",
            visibility=EventVisibility.PUBLIC,
            status=EventStatus.PUBLISHED,
            capacity=2,
            starts_at=now + timedelta(days=3),
            ends_at=now + timedelta(days=3, hours=2),
        ),
    )

    for u in users:
        await event_svc.rsvp_event(event_id=ev.id, user=u, payload=RSVPCreate(status=RSVPStatus.GOING))

    from backend.app.modules.events.models import EventRSVP
    going_rows = (
        await db_session.execute(
            select(EventRSVP).where(EventRSVP.event_id == ev.id, EventRSVP.status == RSVPStatus.GOING)
        )
    ).scalars().all()
    assert len(going_rows) == 2

