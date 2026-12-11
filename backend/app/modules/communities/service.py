"""Pure domain service functions for Communities, Memberships, Rules, and Visibility.

Owned by Person 2 (Communities & Engagement).
Authorization depends only on the auth contract (CurrentUser, PermissionChecker).
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.modules.communities.contracts import CurrentUser, PermissionChecker
from app.modules.communities.models import (
    Community,
    CommunityMembership,
    CommunityRule,
)
from app.modules.communities.repository import CommunityRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _require_community(repo: CommunityRepository, slug_or_id: str) -> Community:
    community = repo.get_by_id_or_slug(slug_or_id)
    if community is None:
        raise LookupError("Community not found.")
    return community


def _require_permission(
    checker: PermissionChecker,
    user: CurrentUser,
    permission: str,
    community_id: str,
) -> None:
    if not checker.has_permission(user, permission, resource_id=community_id):
        raise PermissionError(f"Missing required permission: {permission}")


def create_community(
    repo: CommunityRepository,
    user: CurrentUser,
    *,
    name: str,
    description: str,
    category: str,
    province: str,
    location_label: str,
    access_type: str = "public",
    cover_image_url: str = "",
    rules: list[tuple[str, str]] | None = None,
) -> Community:
    """Create a community; creator becomes active owner."""
    community = Community(
        slug=repo.unique_slug(name),
        name=name.strip(),
        description=description.strip(),
        category=category,
        cover_image_url=cover_image_url,
        location_label=location_label.strip(),
        province=province.strip(),
        access_type=access_type,
        member_count=1,
        created_by_user_id=user.id,
    )
    repo.create_community(community)

    owner_membership = CommunityMembership(
        community_id=community.id,
        user_id=user.id,
        user_name=user.name,
        user_avatar_url=user.avatar_url,
        role="owner",
        role_label="Owner",
        status="active",
        location_label=user.ward_label or location_label.strip(),
    )
    repo.save_membership(owner_membership)

    for idx, (title, desc) in enumerate(rules or [], start=1):
        if desc.strip():
            repo.add_rule(
                CommunityRule(
                    community_id=community.id,
                    position=idx,
                    title=title.strip(),
                    description=desc.strip(),
                )
            )
    repo.db.commit()
    repo.db.refresh(community)
    return community


def discover_communities(
    repo: CommunityRepository,
    *,
    viewer: CurrentUser | None = None,
    category: str | None = None,
    province: str | None = None,
    query: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Community]:
    """Return visibility-filtered communities."""
    return repo.discover(
        viewer_id=viewer.id if viewer else None,
        category=category,
        province=province,
        query=query,
        limit=limit,
        offset=offset,
    )


def join_community(
    repo: CommunityRepository,
    user: CurrentUser,
    slug_or_id: str,
) -> CommunityMembership:
    """Join a community: public -> active, private/restricted -> pending."""
    community = _require_community(repo, slug_or_id)
    membership = repo.get_membership(community.id, user.id)
    if membership is not None:
        if membership.status == "banned":
            raise PermissionError("You are banned from this community.")
        if membership.status in ("active", "pending"):
            return membership

    next_status = "active" if community.access_type == "public" else "pending"
    if membership is None:
        membership = CommunityMembership(
            community_id=community.id,
            user_id=user.id,
            user_name=user.name,
            user_avatar_url=user.avatar_url,
            role="member",
            status=next_status,
            location_label=user.ward_label,
        )
    else:
        membership.status = next_status
        membership.role = "member"
        membership.joined_at = _utcnow()

    repo.save_membership(membership)
    if next_status == "active":
        community.member_count += 1
        repo.db.add(community)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def approve_membership(
    repo: CommunityRepository,
    actor: CurrentUser,
    checker: PermissionChecker,
    slug_or_id: str,
    target_user_id: str,
) -> CommunityMembership:
    """Approve a pending join request (requires community:moderate)."""
    community = _require_community(repo, slug_or_id)
    _require_permission(checker, actor, "community:moderate", community.id)

    membership = repo.get_membership(community.id, target_user_id)
    if membership is None or membership.status != "pending":
        raise LookupError("Pending membership request not found.")

    membership.status = "active"
    membership.joined_at = _utcnow()
    community.member_count += 1
    repo.save_membership(membership)
    repo.db.add(community)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def reject_membership(
    repo: CommunityRepository,
    actor: CurrentUser,
    checker: PermissionChecker,
    slug_or_id: str,
    target_user_id: str,
) -> CommunityMembership:
    """Reject a pending join request (requires community:moderate)."""
    community = _require_community(repo, slug_or_id)
    _require_permission(checker, actor, "community:moderate", community.id)

    membership = repo.get_membership(community.id, target_user_id)
    if membership is None or membership.status != "pending":
        raise LookupError("Pending membership request not found.")

    membership.status = "left"
    repo.save_membership(membership)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def leave_community(
    repo: CommunityRepository,
    user: CurrentUser,
    slug_or_id: str,
) -> CommunityMembership:
    """Leave a community; last active owner cannot leave without transferring ownership."""
    community = _require_community(repo, slug_or_id)
    membership = repo.get_membership(community.id, user.id)
    if membership is None or membership.status not in ("active", "pending"):
        raise LookupError("Active or pending membership not found.")

    if membership.role == "owner" and membership.status == "active":
        if repo.count_active_owners(community.id) <= 1:
            raise ValueError("Last owner cannot leave without transferring ownership.")

    was_active = membership.status == "active"
    membership.status = "left"
    repo.save_membership(membership)
    if was_active and community.member_count > 0:
        community.member_count -= 1
        repo.db.add(community)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def change_member_role(
    repo: CommunityRepository,
    actor: CurrentUser,
    checker: PermissionChecker,
    slug_or_id: str,
    target_user_id: str,
    new_role: str,
) -> CommunityMembership:
    """Change a member's role (requires community:admin; owner changes require community:owner)."""
    if new_role not in ("owner", "admin", "moderator", "member"):
        raise ValueError(f"Invalid role: {new_role}")

    community = _require_community(repo, slug_or_id)
    _require_permission(checker, actor, "community:admin", community.id)

    membership = repo.get_membership(community.id, target_user_id)
    if membership is None or membership.status != "active":
        raise LookupError("Active member not found.")

    if new_role == "owner" or membership.role == "owner":
        _require_permission(checker, actor, "community:owner", community.id)

    if membership.role == "owner" and new_role != "owner":
        if repo.count_active_owners(community.id) <= 1:
            raise ValueError("Cannot demote the last owner of the community.")

    membership.role = new_role
    repo.save_membership(membership)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def ban_member(
    repo: CommunityRepository,
    actor: CurrentUser,
    checker: PermissionChecker,
    slug_or_id: str,
    target_user_id: str,
) -> CommunityMembership:
    """Ban a member (requires community:moderate; cannot ban an owner)."""
    community = _require_community(repo, slug_or_id)
    _require_permission(checker, actor, "community:moderate", community.id)

    membership = repo.get_membership(community.id, target_user_id)
    if membership is None:
        raise LookupError("Membership not found.")
    if membership.role == "owner":
        raise ValueError("Cannot ban a community owner.")

    was_active = membership.status == "active"
    membership.status = "banned"
    repo.save_membership(membership)
    if was_active and community.member_count > 0:
        community.member_count -= 1
        repo.db.add(community)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def unban_member(
    repo: CommunityRepository,
    actor: CurrentUser,
    checker: PermissionChecker,
    slug_or_id: str,
    target_user_id: str,
) -> CommunityMembership:
    """Unban a previously banned member (requires community:moderate)."""
    community = _require_community(repo, slug_or_id)
    _require_permission(checker, actor, "community:moderate", community.id)

    membership = repo.get_membership(community.id, target_user_id)
    if membership is None or membership.status != "banned":
        raise LookupError("Banned membership not found.")

    membership.status = "left"
    repo.save_membership(membership)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def add_community_rule(
    repo: CommunityRepository,
    actor: CurrentUser,
    checker: PermissionChecker,
    slug_or_id: str,
    *,
    title: str,
    description: str,
) -> CommunityRule:
    """Add a rule to a community (requires community:admin)."""
    community = _require_community(repo, slug_or_id)
    _require_permission(checker, actor, "community:admin", community.id)

    existing = repo.list_rules(community.id)
    rule = CommunityRule(
        community_id=community.id,
        position=len(existing) + 1,
        title=title.strip(),
        description=description.strip(),
    )
    repo.add_rule(rule)
    repo.db.commit()
    repo.db.refresh(rule)
    return rule
