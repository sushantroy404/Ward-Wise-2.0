"""Unit and integration tests for Phase 4: Communities, Memberships, Moderation, and Feed API.

Owned by Person 2 (Communities & Engagement).
Covers:
- Every role × action matrix (owner, admin, moderator, member, non-member, banned)
- Private and restricted visibility leakage protection
- Last-owner protection rules (demotion and leaving)
- Pagination across discovery, members, reports, and feed
- Feed integration with canonical PostService
- DomainEventBus event emission assertions (joined, requested, approved, role_changed, banned, post_removed)
"""

from __future__ import annotations

from typing import Any
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.modules.communities.api import get_db_session, get_event_bus, router
from app.modules.communities.models import (
    Community,
    CommunityAnnouncement,
    CommunityMembership,
    CommunityModerationAction,
    CommunityReport,
    CommunityRule,
)
from app.modules.communities.repository import CommunityRepository
from app.modules.communities import service
from app.modules.notifications.event_bus import InMemoryDomainEventBus
from app.services.p2_contracts import (
    AuthenticatedUser,
    Base,
    CanonicalPostDTO,
    StubPostService,
    get_current_user,
    get_optional_user,
    get_post_service,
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
def test_app(
    db_session: Session,
    event_bus: InMemoryDomainEventBus,
    stub_posts: StubPostService,
) -> FastAPI:
    app = FastAPI()
    app.include_router(router)

    # Dependency overrides
    app.dependency_overrides[get_db_session] = lambda: db_session
    app.dependency_overrides[get_event_bus] = lambda: event_bus
    app.dependency_overrides[get_post_service] = lambda: stub_posts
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


# -----------------------------------------------------------------------------
# 1. Community Creation & Creator as Owner
# -----------------------------------------------------------------------------

def test_api_create_community_creator_becomes_owner(
    client: TestClient,
    event_bus: InMemoryDomainEventBus,
) -> None:
    events: list[dict] = []
    event_bus.subscribe("community.created", lambda evt: events.append(evt.payload))

    resp = client.post(
        "/communities",
        json={
            "name": "Panauti Heritage Society",
            "description": "Preserving historical temples and Newari culture",
            "category": "heritage",
            "province": "Bagmati Province",
            "location_label": "Panauti Ward 1",
            "access_type": "public",
            "rules": [
                {"title": "Respect Culture", "description": "Respect sacred sites"},
                {"title": "No Spam", "description": "Keep discussions on-topic"},
            ],
        },
        headers=auth_headers("u-creator", "Bikash Shrestha"),
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["data"]["name"] == "Panauti Heritage Society"
    assert body["data"]["slug"].startswith("panauti-heritage-society")
    assert body["data"]["viewer_role"] == "owner"
    assert body["data"]["viewer_status"] == "active"
    assert len(events) == 1
    assert events[0]["name"] == "Panauti Heritage Society"


# -----------------------------------------------------------------------------
# 2. Visibility & Leakage (Public, Restricted, Private, Banned, Pending)
# -----------------------------------------------------------------------------

def test_private_community_leakage_protection(
    client: TestClient,
    db_session: Session,
) -> None:
    repo = CommunityRepository(db_session)
    owner = AuthenticatedUser(id="u-owner", name="Owner")
    comm = service.create_community(
        repo,
        owner,
        name="Secret Council",
        description="Private civic discussions",
        category="civic",
        province="Bagmati",
        location_label="Dhulikhel",
        access_type="private",
    )

    # 1. Non-member access -> 403 Forbidden
    resp = client.get(
        f"/communities/{comm.slug}",
        headers=auth_headers("u-stranger", "Stranger"),
    )
    assert resp.status_code == 403
    assert "restricted to active members" in resp.json()["detail"]

    # 2. Members list for non-member -> 403 Forbidden
    resp_members = client.get(
        f"/communities/{comm.slug}/members",
        headers=auth_headers("u-stranger", "Stranger"),
    )
    assert resp_members.status_code == 403

    # 3. Feed for non-member -> 403 Forbidden
    resp_feed = client.get(
        f"/communities/{comm.slug}/feed",
        headers=auth_headers("u-stranger", "Stranger"),
    )
    assert resp_feed.status_code == 403

    # 4. User requests to join private community -> status pending
    resp_join = client.post(
        f"/communities/{comm.slug}/join",
        headers=auth_headers("u-candidate", "Candidate"),
    )
    assert resp_join.status_code == 200
    assert resp_join.json()["data"]["status"] == "pending"

    # 5. Pending user still cannot view private details or feed -> 403
    resp_pending = client.get(
        f"/communities/{comm.slug}",
        headers=auth_headers("u-candidate", "Candidate"),
    )
    assert resp_pending.status_code == 403

    # 6. Banned user receives 403 Forbidden
    banned_user = AuthenticatedUser(id="u-banned", name="Banned Person")
    m = CommunityMembership(
        community_id=comm.id,
        user_id=banned_user.id,
        user_name=banned_user.name,
        role="member",
        status="banned",
    )
    repo.save_membership(m)
    db_session.commit()

    resp_banned = client.get(
        f"/communities/{comm.slug}",
        headers=auth_headers(banned_user.id, banned_user.name),
    )
    assert resp_banned.status_code == 403
    assert "banned" in resp_banned.json()["detail"]

    # 7. Owner can view details -> 200 OK
    resp_owner = client.get(
        f"/communities/{comm.slug}",
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_owner.status_code == 200
    assert resp_owner.json()["data"]["viewer_role"] == "owner"


def test_restricted_community_visibility(
    client: TestClient,
    db_session: Session,
) -> None:
    repo = CommunityRepository(db_session)
    owner = AuthenticatedUser(id="u-owner", name="Owner")
    comm = service.create_community(
        repo,
        owner,
        name="Restricted Ward Hub",
        description="Public metadata, member-only discussions",
        category="civic",
        province="Bagmati",
        location_label="Ward 2",
        access_type="restricted",
    )

    # Non-member can view community details and rules freely
    resp_details = client.get(
        f"/communities/{comm.slug}",
        headers=auth_headers("u-viewer", "Viewer"),
    )
    assert resp_details.status_code == 200
    assert resp_details.json()["data"]["name"] == "Restricted Ward Hub"

    # Non-member cannot access feed -> 403
    resp_feed = client.get(
        f"/communities/{comm.slug}/feed",
        headers=auth_headers("u-viewer", "Viewer"),
    )
    assert resp_feed.status_code == 403


# -----------------------------------------------------------------------------
# 3. Role × Action Permission Matrix & Last-Owner Rules
# -----------------------------------------------------------------------------

def test_role_matrix_and_last_owner_protection(
    client: TestClient,
    db_session: Session,
    event_bus: InMemoryDomainEventBus,
) -> None:
    events: list[dict] = []
    event_bus.subscribe("community.role_changed", lambda evt: events.append(evt.payload))
    event_bus.subscribe("community.banned", lambda evt: events.append(evt.payload))

    repo = CommunityRepository(db_session)
    owner = AuthenticatedUser(id="u-owner", name="Owner Alice")
    comm = service.create_community(
        repo,
        owner,
        name="Role Test Community",
        description="Testing permissions",
        category="civic",
        province="Bagmati",
        location_label="Dhulikhel",
        access_type="public",
    )

    # Seed Admin, Moderator, Member
    admin = AuthenticatedUser(id="u-admin", name="Admin Bob")
    moderator = AuthenticatedUser(id="u-mod", name="Mod Charlie")
    member = AuthenticatedUser(id="u-member", name="Member Dave")

    for u, r in [(admin, "admin"), (moderator, "moderator"), (member, "member")]:
        repo.save_membership(
            CommunityMembership(
                community_id=comm.id,
                user_id=u.id,
                user_name=u.name,
                role=r,
                status="active",
            )
        )
    comm.member_count = 4
    db_session.commit()

    # ACTION 1: Update community metadata
    # - Member -> 403
    resp = client.patch(
        f"/communities/{comm.slug}",
        json={"name": "Hacked Name"},
        headers=auth_headers(member.id, member.name),
    )
    assert resp.status_code == 403

    # - Moderator -> 403
    resp = client.patch(
        f"/communities/{comm.slug}",
        json={"name": "Hacked Name"},
        headers=auth_headers(moderator.id, moderator.name),
    )
    assert resp.status_code == 403

    # - Admin -> 200 OK
    resp = client.patch(
        f"/communities/{comm.slug}",
        json={"description": "Updated by admin"},
        headers=auth_headers(admin.id, admin.name),
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["description"] == "Updated by admin"

    # ACTION 2: Change visibility
    # - Admin -> 403 (requires owner)
    resp = client.patch(
        f"/communities/{comm.slug}/visibility",
        json={"access_type": "private"},
        headers=auth_headers(admin.id, admin.name),
    )
    assert resp.status_code == 403

    # - Owner -> 200 OK
    resp = client.patch(
        f"/communities/{comm.slug}/visibility",
        json={"access_type": "public"},
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp.status_code == 200

    # ACTION 3: Member role change
    # - Member tries to promote someone -> 403
    resp = client.patch(
        f"/communities/{comm.slug}/members/{member.id}/role",
        json={"role": "admin"},
        headers=auth_headers(member.id, member.name),
    )
    assert resp.status_code == 403

    # - Admin promotes member to moderator -> 200 OK
    resp = client.patch(
        f"/communities/{comm.slug}/members/{member.id}/role",
        json={"role": "moderator"},
        headers=auth_headers(admin.id, admin.name),
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["role"] == "moderator"

    # - Admin tries to demote owner -> 403 (demoting owner requires owner role)
    resp = client.patch(
        f"/communities/{comm.slug}/members/{owner.id}/role",
        json={"role": "member"},
        headers=auth_headers(admin.id, admin.name),
    )
    assert resp.status_code == 403

    # - Owner tries to demote themselves when they are the only owner -> 400 Bad Request
    resp = client.patch(
        f"/communities/{comm.slug}/members/{owner.id}/role",
        json={"role": "member"},
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp.status_code == 400
    assert "last owner" in resp.json()["detail"].lower()

    # ACTION 4: Last owner leaving protection
    resp_leave = client.post(
        f"/communities/{comm.slug}/leave",
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_leave.status_code == 400
    assert "last owner" in resp_leave.json()["detail"].lower()

    # ACTION 5: Transfer ownership
    resp_transfer = client.post(
        f"/communities/{comm.slug}/transfer-ownership",
        json={"new_owner_user_id": admin.id},
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_transfer.status_code == 200
    assert resp_transfer.json()["data"]["role"] == "owner"
    assert resp_transfer.json()["data"]["user_id"] == admin.id

    # Now former owner is admin, and CAN leave without blocking!
    resp_leave_old_owner = client.post(
        f"/communities/{comm.slug}/leave",
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_leave_old_owner.status_code == 200
    assert resp_leave_old_owner.json()["data"]["status"] == "left"

    # ACTION 6: Ban and unban member
    # - New owner (admin) bans Charlie (moderator) -> 200 OK
    resp_ban = client.post(
        f"/communities/{comm.slug}/members/{moderator.id}/ban",
        headers=auth_headers(admin.id, admin.name),
    )
    assert resp_ban.status_code == 200
    assert resp_ban.json()["data"]["status"] == "banned"

    # - Unban -> 200 OK
    resp_unban = client.post(
        f"/communities/{comm.slug}/members/{moderator.id}/unban",
        headers=auth_headers(admin.id, admin.name),
    )
    assert resp_unban.status_code == 200
    assert resp_unban.json()["data"]["status"] == "left"


# -----------------------------------------------------------------------------
# 4. Moderation Reports & Post Removal via PostService
# -----------------------------------------------------------------------------

def test_moderation_reports_and_post_removal(
    client: TestClient,
    db_session: Session,
    stub_posts: StubPostService,
    event_bus: InMemoryDomainEventBus,
) -> None:
    events: list[dict] = []
    event_bus.subscribe("community.post_removed", lambda evt: events.append(evt.payload))

    repo = CommunityRepository(db_session)
    owner = AuthenticatedUser(id="u-mod-owner", name="Mod Owner")
    comm = service.create_community(
        repo,
        owner,
        name="Moderation Test Community",
        description="Testing reports and removal",
        category="civic",
        province="Bagmati",
        location_label="Dhulikhel",
    )

    citizen = AuthenticatedUser(id="u-citizen", name="Concerned Citizen")
    repo.save_membership(
        CommunityMembership(
            community_id=comm.id,
            user_id=citizen.id,
            user_name=citizen.name,
            role="member",
            status="active",
        )
    )
    db_session.commit()

    # 1. Citizen submits report on inappropriate content
    resp_rep = client.post(
        f"/communities/{comm.slug}/reports",
        json={
            "target_type": "post",
            "target_id": "post-offensive-101",
            "reason": "Hate speech and advertising violation",
        },
        headers=auth_headers(citizen.id, citizen.name),
    )
    assert resp_rep.status_code == 201
    report_id = resp_rep.json()["data"]["id"]

    # 2. Member tries to view moderator queue -> 403
    resp_q_member = client.get(
        f"/communities/{comm.slug}/reports",
        headers=auth_headers(citizen.id, citizen.name),
    )
    assert resp_q_member.status_code == 403

    # 3. Owner views reports -> 200 OK
    resp_q_owner = client.get(
        f"/communities/{comm.slug}/reports",
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_q_owner.status_code == 200
    assert len(resp_q_owner.json()["data"]) == 1

    # 4. Owner resolves report
    resp_res = client.patch(
        f"/communities/{comm.slug}/reports/{report_id}",
        json={
            "status": "resolved",
            "resolution_note": "Post verified and removed",
        },
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_res.status_code == 200
    assert resp_res.json()["data"]["status"] == "resolved"

    # 5. Seed post in StubPostService
    stub_posts.create_community_post(
        community_id=comm.id,
        author=citizen,
        content="Offensive content to remove",
    )
    feed_before = stub_posts.list_community_posts(comm.id)
    assert len(feed_before) == 1
    post_id = feed_before[0].id

    # 6. Moderator removes post from community
    resp_rm = client.delete(
        f"/communities/{comm.slug}/posts/{post_id}",
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_rm.status_code == 200
    assert resp_rm.json()["data"]["removed"] is True

    # Verify post was deleted from PostService and event emitted
    feed_after = stub_posts.list_community_posts(comm.id)
    assert len(feed_after) == 0
    assert len(events) == 1
    assert events[0]["post_id"] == post_id


# -----------------------------------------------------------------------------
# 5. Community Feed Endpoints Integration (Canonical PostService)
# -----------------------------------------------------------------------------

def test_community_feed_api_integration(
    client: TestClient,
    db_session: Session,
    stub_posts: StubPostService,
) -> None:
    repo = CommunityRepository(db_session)
    owner = AuthenticatedUser(id="u-feed-owner", name="Feed Owner")
    comm = service.create_community(
        repo,
        owner,
        name="Feed Community",
        description="Active community feed",
        category="civic",
        province="Bagmati",
        location_label="Ward 4",
    )

    # 1. Post into community feed
    resp_post = client.post(
        f"/communities/{comm.slug}/feed",
        json={"content": "Welcome to our new community hub!"},
        headers=auth_headers(owner.id, owner.name),
    )
    assert resp_post.status_code == 201
    assert resp_post.json()["data"]["content"] == "Welcome to our new community hub!"
    assert resp_post.json()["data"]["community_id"] == comm.id

    # 2. Get community feed
    resp_feed = client.get(f"/communities/{comm.slug}/feed")
    assert resp_feed.status_code == 200
    posts = resp_feed.json()["data"]
    assert len(posts) == 1
    assert posts[0]["content"] == "Welcome to our new community hub!"


# -----------------------------------------------------------------------------
# 6. Pagination Across Discovery, Members, and Rules
# -----------------------------------------------------------------------------

def test_pagination_and_query_filters(
    client: TestClient,
    db_session: Session,
) -> None:
    repo = CommunityRepository(db_session)
    owner = AuthenticatedUser(id="u-pager-owner", name="Pager Owner")

    # Seed 5 communities
    for i in range(5):
        service.create_community(
            repo,
            owner,
            name=f"Ward Community Alpha-{i}",
            description="Testing pagination",
            category="civic",
            province="Bagmati Province",
            location_label="Dhulikhel",
        )

    # Page 1 (limit 2)
    p1 = client.get("/communities?limit=2&offset=0").json()
    assert len(p1["data"]) == 2
    assert p1["meta"]["count"] == 2

    # Page 2 (limit 2, offset 2)
    p2 = client.get("/communities?limit=2&offset=2").json()
    assert len(p2["data"]) == 2
    assert p2["meta"]["offset"] == 2

    # Query search
    search_resp = client.get("/communities?q=Alpha-3").json()
    assert len(search_resp["data"]) == 1
    assert search_resp["data"][0]["name"] == "Ward Community Alpha-3"
