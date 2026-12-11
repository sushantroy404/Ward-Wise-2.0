"""Unit tests for Phase 2 Community domain logic, permissions, and visibility.

Uses FakeCurrentUser and FakePermissionChecker located in tests/ only.
TODO(contract: auth v1): Replace fakes with P1's auth/permission test fixtures
once landed.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.modules.communities.models import Community, CommunityMembership, CommunityRule  # noqa: F401
from app.modules.communities.permissions import CommunityPermissionProvider
from app.modules.communities.repository import CommunityRepository
from app.modules.communities import service
from app.services.p2_contracts import Base


@dataclass(slots=True)
class FakeCurrentUser:
    """Test-only fake for Person 1's CurrentUser contract."""

    id: str
    name: str
    avatar_url: str | None = None
    ward_label: str | None = "Dhulikhel Ward 4"
    role: str = "citizen"


class FakePermissionChecker:
    """Test-only fake delegating to CommunityPermissionProvider."""

    def __init__(self, provider: CommunityPermissionProvider) -> None:
        self.provider = provider

    def has_permission(
        self,
        user: FakeCurrentUser,
        permission: str,
        *,
        resource_id: str | None = None,
    ) -> bool:
        return permission in self.provider.get_permissions(user.id, resource_id=resource_id)


@pytest.fixture()
def repo() -> CommunityRepository:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db: Session = TestingSession()
    try:
        yield CommunityRepository(db)
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_create_community_sets_creator_as_active_owner(repo: CommunityRepository) -> None:
    owner = FakeCurrentUser(id="u-owner", name="Aarav")
    comm = service.create_community(
        repo,
        owner,
        name="Dhulikhel Ward 4",
        description="Local civic hub",
        category="civic",
        province="Bagmati Province",
        location_label="Dhulikhel",
        rules=[("Respect", "Be respectful")],
    )
    membership = repo.get_membership(comm.id, owner.id)
    assert membership is not None
    assert membership.role == "owner"
    assert membership.status == "active"
    assert len(repo.list_rules(comm.id)) == 1


def test_join_public_vs_private_and_visibility_discovery(repo: CommunityRepository) -> None:
    owner = FakeCurrentUser(id="u-owner", name="Aarav")
    outsider = FakeCurrentUser(id="u-out", name="Sita")
    provider = CommunityPermissionProvider(repo)
    checker = FakePermissionChecker(provider)

    pub = service.create_community(
        repo,
        owner,
        name="Public Civic",
        description="Open group",
        category="civic",
        province="Bagmati Province",
        location_label="Kathmandu",
        access_type="public",
    )
    priv = service.create_community(
        repo,
        owner,
        name="Private Council",
        description="Invite/request only",
        category="civic",
        province="Bagmati Province",
        location_label="Kathmandu",
        access_type="private",
    )

    # Outsider only sees public in discovery
    visible = service.discover_communities(repo, viewer=outsider)
    assert [c.id for c in visible] == [pub.id]

    # Join public -> active; join private -> pending
    m_pub = service.join_community(repo, outsider, pub.slug)
    m_priv = service.join_community(repo, outsider, priv.slug)
    assert m_pub.status == "active"
    assert m_priv.status == "pending"

    # Negative auth: non-moderator cannot approve
    with pytest.raises(PermissionError):
        service.approve_membership(repo, outsider, checker, priv.slug, outsider.id)

    # Owner approves -> active -> now visible in discovery
    approved = service.approve_membership(repo, owner, checker, priv.slug, outsider.id)
    assert approved.status == "active"
    visible_after = service.discover_communities(repo, viewer=outsider)
    assert {c.id for c in visible_after} == {pub.id, priv.id}


def test_last_owner_protection_on_leave_and_demote(repo: CommunityRepository) -> None:
    owner = FakeCurrentUser(id="u-owner", name="Aarav")
    member = FakeCurrentUser(id="u-mem", name="Bikash")
    provider = CommunityPermissionProvider(repo)
    checker = FakePermissionChecker(provider)

    comm = service.create_community(
        repo,
        owner,
        name="Ward 5",
        description="Ward 5 group",
        category="local",
        province="Bagmati Province",
        location_label="Patan",
    )
    service.join_community(repo, member, comm.slug)

    # Sole owner cannot leave or demote self
    with pytest.raises(ValueError, match="Last owner"):
        service.leave_community(repo, owner, comm.slug)
    with pytest.raises(ValueError, match="last owner"):
        service.change_member_role(repo, owner, checker, comm.slug, owner.id, "admin")

    # Promote member to owner, then original owner can leave
    promoted = service.change_member_role(repo, owner, checker, comm.slug, member.id, "owner")
    assert promoted.role == "owner"
    left = service.leave_community(repo, owner, comm.slug)
    assert left.status == "left"


def test_role_changes_ban_unban_and_negative_auth(repo: CommunityRepository) -> None:
    owner = FakeCurrentUser(id="u-owner", name="Aarav")
    mod = FakeCurrentUser(id="u-mod", name="Nisha")
    member = FakeCurrentUser(id="u-mem", name="Ramesh")
    provider = CommunityPermissionProvider(repo)
    checker = FakePermissionChecker(provider)

    comm = service.create_community(
        repo,
        owner,
        name="Lalitpur Eco",
        description="Eco group",
        category="environment",
        province="Bagmati Province",
        location_label="Lalitpur",
    )
    service.join_community(repo, mod, comm.slug)
    service.join_community(repo, member, comm.slug)
    service.change_member_role(repo, owner, checker, comm.slug, mod.id, "moderator")

    # Negative auth: moderator cannot change roles or add rules
    with pytest.raises(PermissionError):
        service.change_member_role(repo, mod, checker, comm.slug, member.id, "admin")
    with pytest.raises(PermissionError):
        service.add_community_rule(repo, mod, checker, comm.slug, title="R1", description="Desc")

    # Negative auth: cannot ban owner
    with pytest.raises(ValueError, match="Cannot ban"):
        service.ban_member(repo, mod, checker, comm.slug, owner.id)

    # Moderator bans member -> member cannot rejoin
    banned = service.ban_member(repo, mod, checker, comm.slug, member.id)
    assert banned.status == "banned"
    with pytest.raises(PermissionError, match="banned"):
        service.join_community(repo, member, comm.slug)

    # Unban -> left -> can rejoin
    unbanned = service.unban_member(repo, mod, checker, comm.slug, member.id)
    assert unbanned.status == "left"
    rejoined = service.join_community(repo, member, comm.slug)
    assert rejoined.status == "active"
