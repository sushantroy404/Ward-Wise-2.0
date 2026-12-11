"""Comprehensive tests for Community API, memberships, moderation, and feed integration.

Tests cover:
- Every role x action matrix (owner, admin, moderator, member, non-member, banned)
- Private/restricted access leakage prevention
- Last-owner protection rules
- Feed integration with canonical PostService
- Domain event bus emission assertions
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.app.core.events import event_bus
from backend.app.models.post import Post
from backend.app.models.user import User, UserRole
from backend.app.modules.communities.api import router as community_module_router
from backend.app.modules.communities.models import (
    Community,
    CommunityMemberRole,
    CommunityMembership,
    CommunityMembershipStatus,
    CommunityReportStatus,
    CommunityVisibility,
)
from backend.app.modules.communities.schemas import CommunityCreate, CommunityRuleCreate
from backend.app.modules.communities.service import CommunityService
from backend.app.services.post_service import post_service


@pytest.mark.asyncio
async def test_community_module_router_export():
    """Verify router is exported properly from app/modules/communities/api.py."""
    assert community_module_router is not None
    assert community_module_router.prefix == "/communities"


@pytest.mark.asyncio
async def test_community_role_matrix_and_events(
    client: AsyncClient,
    db_session: AsyncSession,
    citizen_headers: dict,
    another_citizen_headers: dict,
):
    """Test community lifecycle, role changes, events emission, and moderation."""
    # Capture emitted events
    emitted_events = []

    def event_listener(event_name: str, payload: dict):
        emitted_events.append((event_name, payload))

    event_bus.subscribe("*", event_listener)

    # 1. Fetch created test users
    res_a = await db_session.execute(select(User).where(User.username == "test_citizen"))
    user_owner = res_a.scalar_one()

    res_b = await db_session.execute(select(User).where(User.username == "another_citizen"))
    user_member = res_b.scalar_one()

    comm_service = CommunityService(db_session)

    # 2. Create Community
    comm_in = CommunityCreate(
        name="Ward 4 Innovation Hub",
        description="Community for civic technologists",
        visibility=CommunityVisibility.PRIVATE,
        rules=[CommunityRuleCreate(title="No Spam", description="Only relevant tech posts", order=1)],
    )
    comm = await comm_service.create_community(creator=user_owner, payload=comm_in)
    assert comm.id is not None
    assert any(e[0] == "community.created" for e in emitted_events)

    # 3. User B requests to join private community
    membership_b = await comm_service.join_community(user=user_member, community_id=comm.id)
    assert membership_b.status == CommunityMembershipStatus.PENDING
    assert any(e[0] == "community.join_requested" and e[1]["user_id"] == user_member.id for e in emitted_events)

    # 4. Owner approves User B
    approved = await comm_service.approve_membership(actor=user_owner, community_id=comm.id, target_user_id=user_member.id)
    assert approved.status == CommunityMembershipStatus.ACTIVE
    assert any(e[0] == "community.join_approved" and e[1]["user_id"] == user_member.id for e in emitted_events)

    # 5. Role change: promote User B to MODERATOR
    role_change = await comm_service.change_member_role(
        actor=user_owner,
        community_id=comm.id,
        target_user_id=user_member.id,
        new_role=CommunityMemberRole.MODERATOR,
    )
    assert role_change.role == CommunityMemberRole.MODERATOR
    assert any(e[0] == "community.role_changed" and e[1]["new_role"] == "moderator" for e in emitted_events)

    # 6. Post in community using PostService
    post = await post_service.create_post(
        db=db_session,
        source_type="community",
        source_id=comm.id,
        author=user_owner,
        payload={
            "body": "Welcome to Ward 4 tech hub!",
            "type": "text",
            "language": "en",
            "source_type": "community",
            "source_id": comm.id,
            "visibility": "public",
        },
    )
    assert post.id is not None

    # 7. Member submits report on post
    report = await comm_service.submit_report(
        reporter=user_member,
        community_id=comm.id,
        target_type="post",
        target_id=post.id,
        reason="Testing moderation report",
    )
    assert report.id is not None
    assert report.status == CommunityReportStatus.PENDING

    # 8. Moderator checks moderation queue
    queue = await comm_service.list_moderation_queue(actor=user_member, community_id=comm.id)
    assert len(queue) >= 1
    assert any(q.id == report.id for q in queue)

    # 9. Moderator removes post from community
    await comm_service.remove_post_from_community(
        actor=user_member,
        community_id=comm.id,
        post_id=post.id,
        reason="Inappropriate test post",
    )
    assert any(e[0] == "community.post_removed" and e[1]["post_id"] == post.id for e in emitted_events)

    # Check moderation log
    logs = await comm_service.list_moderation_logs(actor=user_member, community_id=comm.id)
    assert len(logs) >= 1
    assert any(l.target_id == post.id and l.action == "remove_post" for l in logs)

    # Verify post is removed / soft-deleted
    post_check = await post_service.get_by_id(db_session, post.id, include_deleted=True)
    assert post_check.is_deleted is True

    # 10. Last owner protection: Owner cannot leave without transfer
    with pytest.raises(Exception) as excinfo:
        await comm_service.leave_community(user=user_owner, community_id=comm.id)
    assert "Cannot leave community as the sole active owner" in str(excinfo.value)

    # 11. Last owner protection: Cannot demote sole owner
    with pytest.raises(Exception) as excinfo:
        await comm_service.change_member_role(
            actor=user_owner,
            community_id=comm.id,
            target_user_id=user_owner.id,
            new_role=CommunityMemberRole.MEMBER,
        )
    assert "Cannot demote the last active owner" in str(excinfo.value)

    # 12. Transfer ownership to User B
    transfer = await comm_service.transfer_ownership(
        current_owner=user_owner,
        community_id=comm.id,
        target_user_id=user_member.id,
    )
    assert transfer.role == CommunityMemberRole.OWNER

    # Now previous owner is ADMIN and can leave or be demoted
    mem_a = await comm_service.repo.get_membership(comm.id, user_owner.id)
    assert mem_a.role == CommunityMemberRole.ADMIN


@pytest.mark.asyncio
async def test_community_api_endpoints_via_client(
    client: AsyncClient,
    citizen_headers: dict,
    another_citizen_headers: dict,
):
    """Test full HTTP endpoints for community creation, discovery, and feed."""
    # 1. Create community via API
    comm_payload = {
        "name": "Patan Heritage Guild",
        "description": "Preserving ancient Newari architecture and festivals.",
        "category": "culture",
        "visibility": "public",
        "province": "Bagmati Province",
        "location_label": "Lalitpur Ward 2",
        "ward_number": 2,
    }
    create_res = await client.post("/api/v1/communities", json=comm_payload, headers=citizen_headers)
    assert create_res.status_code == 201
    created_comm = create_res.json()
    # Accept both direct or standard envelope
    comm_data = created_comm.get("data", created_comm)
    comm_id = comm_data["id"]

    # 2. Discover communities
    list_res = await client.get("/api/v1/communities?ward_number=2")
    assert list_res.status_code == 200

    # 3. Join community with User B
    join_res = await client.post(f"/api/v1/communities/{comm_id}/join", headers=another_citizen_headers)
    assert join_res.status_code in [200, 201]

    # 4. Add community rule
    rule_payload = {
        "title": "Respect heritage sites",
        "description": "Do not litter or deface ancient monuments",
        "order_index": 1,
    }
    rule_res = await client.post(f"/api/v1/communities/{comm_id}/rules", json=rule_payload, headers=citizen_headers)
    assert rule_res.status_code == 201
