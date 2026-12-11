"""Unit and integration tests for Community domain business logic.

Uses FakeCurrentUser and fake permission checker located strictly in tests/
per Phase 2 auth contract requirements.
TODO(contract: auth vN): Replace test fakes with official P1 Auth dependencies when landed.
"""

import uuid
import pytest
import pytest_asyncio
from dataclasses import dataclass
from typing import Optional, Set
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from backend.app.db.base import Base
from backend.app.core.exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
)
from backend.app.modules.communities.models import (
    Community,
    CommunityCategory,
    CommunityMemberRole,
    CommunityMembership,
    CommunityMembershipStatus,
    CommunityRule,
    CommunityVisibility,
)
from backend.app.modules.communities.permissions import (
    CommunityPermissionProvider,
    check_community_visibility,
)
from backend.app.modules.communities.repository import CommunityRepository
from backend.app.modules.communities.schemas import (
    CommunityCreate,
    CommunityRuleCreate,
    CommunityUpdate,
)
from backend.app.modules.communities.service import CommunityService


# =============================================================================
# Auth Contract Test Fakes
# TODO(contract: auth vN): Use real P1 Auth & CurrentUser when integrated.
# =============================================================================

@dataclass
class FakeCurrentUser:
    """Fake CurrentUser adhering to auth contract."""
    id: str
    email: str
    role: str = "citizen"
    ward_number: Optional[int] = 4
    municipality: str = "Dhulikhel"


class FakePermissionChecker:
    """Fake permission checker adhering to auth contract."""
    def __init__(self, allowed_roles: Set[str]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, user: FakeCurrentUser) -> bool:
        return user.role in self.allowed_roles


# Test DB setup for community isolated tests
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DB_URL, echo=False)
TestingSession = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def mem_db():
    async with test_engine.begin() as conn:
        # Create tables for Community, CommunityMembership, CommunityRule
        await conn.run_sync(Base.metadata.create_all)
    async with TestingSession() as session:
        yield session
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
def owner_user():
    return FakeCurrentUser(id=str(uuid.uuid4()), email="owner@test.com", role="citizen")


@pytest.fixture
def admin_user():
    return FakeCurrentUser(id=str(uuid.uuid4()), email="admin_user@test.com", role="citizen")


@pytest.fixture
def member_user():
    return FakeCurrentUser(id=str(uuid.uuid4()), email="member@test.com", role="citizen")


@pytest.fixture
def outsider_user():
    return FakeCurrentUser(id=str(uuid.uuid4()), email="outsider@test.com", role="citizen")


@pytest.fixture
def system_admin():
    return FakeCurrentUser(id=str(uuid.uuid4()), email="sysadmin@wardwise.np", role="admin")


# =============================================================================
# Business Rule Tests
# =============================================================================

@pytest.mark.asyncio
async def test_create_community_creator_becomes_owner(mem_db: AsyncSession, owner_user: FakeCurrentUser):
    """Rule 1: Creator of a community automatically becomes active OWNER."""
    service = CommunityService(mem_db)
    payload = CommunityCreate(
        name="Dhulikhel Youth Forum",
        description="A group for local youths",
        category=CommunityCategory.CIVIC,
        visibility=CommunityVisibility.PUBLIC,
        rules=[
            CommunityRuleCreate(title="Be Respectful", description="Keep discussions constructive"),
            CommunityRuleCreate(title="No Spam", description="No self promotional material"),
        ],
    )

    result = await service.create_community(creator=owner_user, payload=payload)
    assert result.name == "Dhulikhel Youth Forum"
    assert result.slug == "dhulikhel-youth-forum"
    assert result.creator_id == owner_user.id
    assert result.member_count == 1
    assert result.user_role == CommunityMemberRole.OWNER.value
    assert result.user_membership_status == CommunityMembershipStatus.ACTIVE.value
    assert len(result.rules) == 2

    # Verify membership persisted
    repo = CommunityRepository(mem_db)
    membership = await repo.get_membership(result.id, owner_user.id)
    assert membership is not None
    assert membership.role == CommunityMemberRole.OWNER
    assert membership.status == CommunityMembershipStatus.ACTIVE


@pytest.mark.asyncio
async def test_join_public_community_becomes_active(
    mem_db: AsyncSession, owner_user: FakeCurrentUser, member_user: FakeCurrentUser
):
    """Rule 2: Joining a public community creates an ACTIVE membership immediately."""
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Public Cleanup",
            description="Ward 4 cleanups",
            visibility=CommunityVisibility.PUBLIC,
        ),
    )

    membership = await service.join_community(member_user, comm.id)
    assert membership.status == CommunityMembershipStatus.ACTIVE
    assert membership.role == CommunityMemberRole.MEMBER

    # Verify member count incremented to 2
    fetched = await service.get_community(comm.id, viewer=member_user)
    assert fetched.member_count == 2
    assert fetched.user_membership_status == CommunityMembershipStatus.ACTIVE.value


@pytest.mark.asyncio
async def test_join_private_community_becomes_pending(
    mem_db: AsyncSession, owner_user: FakeCurrentUser, member_user: FakeCurrentUser
):
    """Rule 3: Joining a private community sets status to PENDING until approved."""
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Private Planning Committee",
            description="Restricted committee",
            visibility=CommunityVisibility.PRIVATE,
        ),
    )

    join_res = await service.join_community(member_user, comm.id)
    assert join_res.status == CommunityMembershipStatus.PENDING

    # Member count should remain 1 until approved
    fetched = await service.get_community(comm.id, viewer=owner_user)
    assert fetched.member_count == 1


@pytest.mark.asyncio
async def test_approve_and_reject_membership(
    mem_db: AsyncSession, owner_user: FakeCurrentUser, member_user: FakeCurrentUser, outsider_user: FakeCurrentUser
):
    """Rule 4: Only owner/admin can approve or reject pending memberships."""
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Private Group",
            description="Description for private group testing",
            visibility=CommunityVisibility.PRIVATE,
        ),
    )

    await service.join_community(member_user, comm.id)

    # Negative test: unauthorized outsider cannot approve
    with pytest.raises(ForbiddenException):
        await service.approve_membership(actor=outsider_user, community_id=comm.id, target_user_id=member_user.id)

    # Owner approves member
    approved = await service.approve_membership(actor=owner_user, community_id=comm.id, target_user_id=member_user.id)
    assert approved.status == CommunityMembershipStatus.ACTIVE

    # Verify member count updated
    comm_detail = await service.get_community(comm.id, viewer=owner_user)
    assert comm_detail.member_count == 2

    # Now test reject with a second user
    await service.join_community(outsider_user, comm.id)
    await service.reject_membership(actor=owner_user, community_id=comm.id, target_user_id=outsider_user.id)

    repo = CommunityRepository(mem_db)
    outsider_mem = await repo.get_membership(comm.id, outsider_user.id)
    assert outsider_mem.status == CommunityMembershipStatus.LEFT


@pytest.mark.asyncio
async def test_last_owner_protection_on_leave(
    mem_db: AsyncSession, owner_user: FakeCurrentUser, member_user: FakeCurrentUser
):
    """Rule 5: Last active owner cannot leave without transferring ownership."""
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Sole Owner Guild",
            description="Testing last owner leave",
            visibility=CommunityVisibility.PUBLIC,
        ),
    )

    # Owner attempts to leave as sole owner -> forbidden
    with pytest.raises(ForbiddenException) as exc_info:
        await service.leave_community(user=owner_user, community_id=comm.id)
    assert "sole active owner" in str(exc_info.value.detail).lower()

    # Normal member joins then leaves successfully
    await service.join_community(member_user, comm.id)
    await service.leave_community(user=member_user, community_id=comm.id)

    repo = CommunityRepository(mem_db)
    mem = await repo.get_membership(comm.id, member_user.id)
    assert mem.status == CommunityMembershipStatus.LEFT


@pytest.mark.asyncio
async def test_role_changes_and_hierarchy(
    mem_db: AsyncSession,
    owner_user: FakeCurrentUser,
    admin_user: FakeCurrentUser,
    member_user: FakeCurrentUser,
):
    """Rule 6: Role change rules & admin/owner boundaries:
    - Owner can promote member to admin.
    - Admin cannot promote anyone to owner.
    - Admin cannot demote owner.
    - Owner can demote admin.
    - Sole owner cannot be demoted.
    """
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Hierarchy Test",
            description="Description for hierarchy testing",
            visibility=CommunityVisibility.PUBLIC,
        ),
    )

    await service.join_community(admin_user, comm.id)
    await service.join_community(member_user, comm.id)

    # Owner promotes admin_user to ADMIN
    res = await service.change_member_role(
        actor=owner_user,
        community_id=comm.id,
        target_user_id=admin_user.id,
        new_role=CommunityMemberRole.ADMIN,
    )
    assert res.role == CommunityMemberRole.ADMIN

    # Negative test: Admin attempts to demote Owner -> Forbidden
    with pytest.raises(ForbiddenException):
        await service.change_member_role(
            actor=admin_user,
            community_id=comm.id,
            target_user_id=owner_user.id,
            new_role=CommunityMemberRole.MEMBER,
        )

    # Negative test: Admin attempts to promote Member to Owner -> Forbidden
    with pytest.raises(ForbiddenException):
        await service.change_member_role(
            actor=admin_user,
            community_id=comm.id,
            target_user_id=member_user.id,
            new_role=CommunityMemberRole.OWNER,
        )

    # Negative test: Cannot demote sole active owner
    with pytest.raises(ForbiddenException):
        await service.change_member_role(
            actor=owner_user,
            community_id=comm.id,
            target_user_id=owner_user.id,
            new_role=CommunityMemberRole.ADMIN,
        )


@pytest.mark.asyncio
async def test_transfer_ownership(
    mem_db: AsyncSession, owner_user: FakeCurrentUser, member_user: FakeCurrentUser
):
    """Rule 7: Transfer ownership promotes target to OWNER and demotes previous owner to ADMIN."""
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Transfer Test",
            description="Description for transfer testing",
            visibility=CommunityVisibility.PUBLIC,
        ),
    )

    await service.join_community(member_user, comm.id)

    # Transfer ownership to member
    res = await service.transfer_ownership(
        current_owner=owner_user,
        community_id=comm.id,
        target_user_id=member_user.id,
    )
    assert res.role == CommunityMemberRole.OWNER

    # Check previous owner was demoted to ADMIN
    repo = CommunityRepository(mem_db)
    old_owner_mem = await repo.get_membership(comm.id, owner_user.id)
    assert old_owner_mem.role == CommunityMemberRole.ADMIN


@pytest.mark.asyncio
async def test_ban_and_unban_rules(
    mem_db: AsyncSession,
    owner_user: FakeCurrentUser,
    admin_user: FakeCurrentUser,
    member_user: FakeCurrentUser,
):
    """Rule 8: Ban/Unban rules:
    - Admin/Owner can ban members.
    - Admin cannot ban Owner.
    - Cannot ban yourself.
    - Cannot ban sole owner.
    - Banned user cannot rejoin.
    - Unban sets status to LEFT.
    """
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(name="Banning Guild", description="Description for banning guild"),
    )

    await service.join_community(admin_user, comm.id)
    await service.join_community(member_user, comm.id)
    await service.change_member_role(owner_user, comm.id, admin_user.id, CommunityMemberRole.ADMIN)

    # Cannot ban yourself
    with pytest.raises(BadRequestException):
        await service.ban_member(actor=owner_user, community_id=comm.id, target_user_id=owner_user.id)

    # Admin cannot ban Owner
    with pytest.raises(ForbiddenException):
        await service.ban_member(actor=admin_user, community_id=comm.id, target_user_id=owner_user.id)

    # Owner bans member
    banned = await service.ban_member(
        actor=owner_user,
        community_id=comm.id,
        target_user_id=member_user.id,
        reason="Harassment",
    )
    assert banned.status == CommunityMembershipStatus.BANNED
    assert banned.banned_reason == "Harassment"

    # Member count should decrement
    repo = CommunityRepository(mem_db)
    c = await repo.get_by_id(comm.id)
    assert c.member_count == 2

    # Banned member cannot join
    with pytest.raises(ForbiddenException) as exc:
        await service.join_community(member_user, comm.id)
    assert "banned" in str(exc.value.detail).lower()

    # Unban
    unbanned = await service.unban_member(actor=owner_user, community_id=comm.id, target_user_id=member_user.id)
    assert unbanned.status == CommunityMembershipStatus.LEFT


@pytest.mark.asyncio
async def test_visibility_and_discovery_filtering(
    mem_db: AsyncSession,
    owner_user: FakeCurrentUser,
    member_user: FakeCurrentUser,
    outsider_user: FakeCurrentUser,
    system_admin: FakeCurrentUser,
):
    """Rule 9: Visibility-filtered discovery queries:
    - Public communities are visible to everyone.
    - Private communities are visible ONLY to active members or system admins.
    - Non-members receive 403 when trying to access private community directly.
    """
    service = CommunityService(mem_db)

    # Public community
    pub_comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(name="Public Park Cleanup", description="Public"),
    )

    # Private community
    priv_comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Secret Ward Committee",
            description="Private",
            visibility=CommunityVisibility.PRIVATE,
        ),
    )

    # Add member_user to private community
    await service.join_community(member_user, priv_comm.id)
    await service.approve_membership(owner_user, priv_comm.id, member_user.id)

    # 1. Outsider lists communities -> should only see public community
    outsider_list = await service.list_communities(viewer=outsider_user)
    ids = [c.id for c in outsider_list]
    assert pub_comm.id in ids
    assert priv_comm.id not in ids

    # 2. Member lists communities -> sees both
    member_list = await service.list_communities(viewer=member_user)
    ids = [c.id for c in member_list]
    assert pub_comm.id in ids
    assert priv_comm.id in ids

    # 3. System admin lists communities -> sees both
    admin_list = await service.list_communities(viewer=system_admin)
    ids = [c.id for c in admin_list]
    assert pub_comm.id in ids
    assert priv_comm.id in ids

    # 4. Direct access: outsider forbidden on private community
    with pytest.raises(ForbiddenException):
        await service.get_community(priv_comm.id, viewer=outsider_user)

    # 5. Direct access: member allowed on private community
    mem_view = await service.get_community(priv_comm.id, viewer=member_user)
    assert mem_view.id == priv_comm.id


@pytest.mark.asyncio
async def test_community_permission_provider_and_visibility_checker(
    mem_db: AsyncSession,
    owner_user: FakeCurrentUser,
    member_user: FakeCurrentUser,
    outsider_user: FakeCurrentUser,
    system_admin: FakeCurrentUser,
):
    """Rule 10: CommunityPermissionProvider and check_community_visibility hook."""
    service = CommunityService(mem_db)
    comm = await service.create_community(
        creator=owner_user,
        payload=CommunityCreate(
            name="Testing Permissions",
            description="Description for permission testing",
            visibility=CommunityVisibility.PRIVATE,
        ),
    )

    provider = CommunityPermissionProvider()

    # Owner permissions
    assert await provider.has_permission(mem_db, owner_user, "community.manage", comm.id) is True
    assert await provider.has_permission(mem_db, owner_user, "community.transfer_ownership", comm.id) is True

    # Outsider has no permissions on private community
    assert await provider.has_permission(mem_db, outsider_user, "community.post", comm.id) is False
    assert await provider.has_permission(mem_db, outsider_user, "community.view", comm.id) is False

    # System admin has full override
    assert await provider.has_permission(mem_db, system_admin, "community.manage", comm.id) is True

    # Check SourceVisibilityChecker hook
    # Outsider cannot view private community
    assert await check_community_visibility(mem_db, comm.id, outsider_user) is False

    # Owner can view
    assert await check_community_visibility(mem_db, comm.id, owner_user) is True

    # System admin can view
    assert await check_community_visibility(mem_db, comm.id, system_admin) is True
