"""Domain service functions for Communities, Memberships, Rules, Moderation, and Community Feed.

Owned by Person 2 (Communities & Engagement).
Integrates with Person 1's Canonical PostService and DomainEventBus.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.modules.communities.contracts import CurrentUser, PermissionChecker
from app.modules.communities.models import (
    Community,
    CommunityMembership,
    CommunityModerationAction,
    CommunityReport,
    CommunityRule,
)
from app.modules.communities.permissions import CommunityPermissionProvider
from app.modules.communities.repository import CommunityRepository
from app.services.p2_contracts import (
    AuthenticatedUser,
    CanonicalPostDTO,
    PostServiceProtocol,
    get_post_service,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _require_community(repo: CommunityRepository, slug_or_id: str) -> Community:
    community = repo.get_by_id_or_slug(slug_or_id)
    if community is None:
        raise LookupError("Community not found.")
    return community


def _check_permission(
    repo: CommunityRepository,
    user: CurrentUser,
    permission: str,
    community_id: str,
    checker: PermissionChecker | None = None,
) -> None:
    if checker is not None:
        if not checker.has_permission(user, permission, resource_id=community_id):
            raise PermissionError(f"Missing required permission: {permission}")
    else:
        provider = CommunityPermissionProvider(repo)
        perms = provider.get_permissions(user.id, resource_id=community_id)
        if permission not in perms:
            raise PermissionError(f"Missing required permission: {permission}")


def _emit_event(
    event_bus: Any | None,
    event_name: str,
    actor_id: str,
    payload: dict[str, Any],
) -> None:
    if event_bus and hasattr(event_bus, "publish"):
        event_bus.publish(event_name=event_name, actor_id=actor_id, payload=payload)


# ---------------------------------------------------------------------------
# Community Lifecycle & Visibility
# ---------------------------------------------------------------------------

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
    event_bus: Any | None = None,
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

    _emit_event(
        event_bus,
        "community.created",
        user.id,
        {"community_id": community.id, "slug": community.slug, "name": community.name},
    )
    return community


def get_community_details(
    repo: CommunityRepository,
    slug_or_id: str,
    viewer: CurrentUser | None = None,
) -> tuple[Community, CommunityMembership | None]:
    """Fetch community with strict visibility and access-level checks."""
    community = _require_community(repo, slug_or_id)
    membership = repo.get_membership(community.id, viewer.id) if viewer else None

    if membership and membership.status == "banned":
        raise PermissionError("You are banned from this community.")

    if community.access_type == "private":
        if not membership or membership.status != "active":
            raise PermissionError("Access restricted to active members of this private community.")

    return community, membership


def discover_communities(
    repo: CommunityRepository,
    *,
    viewer: CurrentUser | None = None,
    category: str | None = None,
    province: str | None = None,
    query: str | None = None,
    trending: bool = False,
    ward_label: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Community]:
    """Return visibility-filtered communities."""
    return repo.discover(
        viewer_id=viewer.id if viewer else None,
        category=category,
        province=province,
        query=query,
        trending=trending,
        ward_label=ward_label,
        limit=limit,
        offset=offset,
    )


def update_community(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    *,
    checker: PermissionChecker | None = None,
    name: str | None = None,
    description: str | None = None,
    category: str | None = None,
    province: str | None = None,
    location_label: str | None = None,
    cover_image_url: str | None = None,
) -> Community:
    """Update community details (requires community:admin)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:admin", community.id, checker)

    if name:
        community.name = name.strip()
    if description is not None:
        community.description = description.strip()
    if category:
        community.category = category
    if province:
        community.province = province.strip()
    if location_label:
        community.location_label = location_label.strip()
    if cover_image_url is not None:
        community.cover_image_url = cover_image_url.strip()

    repo.update_community(community)
    repo.db.commit()
    repo.db.refresh(community)
    return community


def change_community_visibility(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    new_access_type: str,
    checker: PermissionChecker | None = None,
) -> Community:
    """Change community visibility/access type (requires community:owner)."""
    if new_access_type not in ("public", "private", "restricted"):
        raise ValueError(f"Invalid access_type: {new_access_type}")

    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:owner", community.id, checker)

    community.access_type = new_access_type
    repo.update_community(community)
    repo.db.commit()
    repo.db.refresh(community)
    return community


def archive_community(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    checker: PermissionChecker | None = None,
) -> Community:
    """Archive / soft delete a community (requires community:owner)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:owner", community.id, checker)

    repo.archive_community(community)
    repo.db.commit()
    return community


# ---------------------------------------------------------------------------
# Membership Lifecycle & Role Management
# ---------------------------------------------------------------------------

def join_community(
    repo: CommunityRepository,
    user: CurrentUser,
    slug_or_id: str,
    event_bus: Any | None = None,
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

    if next_status == "active":
        _emit_event(
            event_bus,
            "community.joined",
            user.id,
            {"community_id": community.id, "user_id": user.id, "user_name": user.name},
        )
    else:
        _emit_event(
            event_bus,
            "community.join_requested",
            user.id,
            {"community_id": community.id, "user_id": user.id, "user_name": user.name},
        )

    return membership


def request_to_join(
    repo: CommunityRepository,
    user: CurrentUser,
    slug_or_id: str,
    event_bus: Any | None = None,
) -> CommunityMembership:
    """Explicit request-to-join for private or restricted communities."""
    return join_community(repo, user, slug_or_id, event_bus=event_bus)


def approve_membership(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_checker: Any,
    target_or_slug: Any,
    target_user_id: str | None = None,
    checker: PermissionChecker | None = None,
    event_bus: Any | None = None,
) -> CommunityMembership:
    """Approve a pending join request (requires community:moderate)."""
    if hasattr(slug_or_checker, "has_permission"):
        real_checker = slug_or_checker
        slug_or_id = str(target_or_slug)
        real_target_user_id = str(target_user_id)
    else:
        slug_or_id = str(slug_or_checker)
        real_target_user_id = str(target_or_slug)
        real_checker = checker

    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, real_checker)

    membership = repo.get_membership(community.id, real_target_user_id)
    if membership is None or membership.status != "pending":
        raise LookupError("Pending membership request not found.")

    membership.status = "active"
    membership.joined_at = _utcnow()
    community.member_count += 1
    repo.save_membership(membership)
    repo.db.add(community)
    repo.db.commit()
    repo.db.refresh(membership)

    _emit_event(
        event_bus,
        "community.join_approved",
        actor.id,
        {
            "community_id": community.id,
            "target_user_id": real_target_user_id,
            "target_user_name": membership.user_name,
        },
    )
    return membership


def reject_membership(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_checker: Any,
    target_or_slug: Any,
    target_user_id: str | None = None,
    checker: PermissionChecker | None = None,
) -> CommunityMembership:
    """Reject a pending join request (requires community:moderate)."""
    if hasattr(slug_or_checker, "has_permission"):
        real_checker = slug_or_checker
        slug_or_id = str(target_or_slug)
        real_target_user_id = str(target_user_id)
    else:
        slug_or_id = str(slug_or_checker)
        real_target_user_id = str(target_or_slug)
        real_checker = checker

    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, real_checker)

    membership = repo.get_membership(community.id, real_target_user_id)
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


def invite_member(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    target_user_id: str,
    target_user_name: str | None = None,
    role: str = "member",
    checker: PermissionChecker | None = None,
) -> CommunityMembership:
    """Invite a user to the community (requires community:participate or community:admin)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:participate", community.id, checker)

    membership = repo.get_membership(community.id, target_user_id)
    if membership is not None and membership.status == "active":
        return membership

    status = "active" if community.access_type == "public" else "pending"
    if membership is None:
        membership = CommunityMembership(
            community_id=community.id,
            user_id=target_user_id,
            user_name=target_user_name or f"User {target_user_id}",
            role=role,
            status=status,
        )
    else:
        membership.status = status
        membership.role = role

    repo.save_membership(membership)
    if status == "active":
        community.member_count += 1
        repo.db.add(community)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


def change_member_role(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_checker: Any,
    target_or_slug: Any,
    role_or_target: Any,
    new_role: str | None = None,
    checker: PermissionChecker | None = None,
    event_bus: Any | None = None,
) -> CommunityMembership:
    """Change a member's role (requires community:admin; owner changes require community:owner)."""
    if hasattr(slug_or_checker, "has_permission"):
        real_checker = slug_or_checker
        slug_or_id = str(target_or_slug)
        real_target_user_id = str(role_or_target)
        real_new_role = str(new_role)
    else:
        slug_or_id = str(slug_or_checker)
        real_target_user_id = str(target_or_slug)
        real_new_role = str(role_or_target)
        real_checker = checker

    if real_new_role not in ("owner", "admin", "moderator", "member"):
        raise ValueError(f"Invalid role: {real_new_role}")

    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:admin", community.id, real_checker)

    membership = repo.get_membership(community.id, real_target_user_id)
    if membership is None or membership.status != "active":
        raise LookupError("Active member not found.")

    if real_new_role == "owner" or membership.role == "owner":
        _check_permission(repo, actor, "community:owner", community.id, real_checker)

    if membership.role == "owner" and real_new_role != "owner":
        if repo.count_active_owners(community.id) <= 1:
            raise ValueError("Cannot demote the last owner of the community.")

    old_role = membership.role
    membership.role = real_new_role
    repo.save_membership(membership)
    repo.db.commit()
    repo.db.refresh(membership)

    _emit_event(
        event_bus,
        "community.role_changed",
        actor.id,
        {
            "community_id": community.id,
            "target_user_id": real_target_user_id,
            "old_role": old_role,
            "new_role": real_new_role,
        },
    )
    return membership


def transfer_ownership(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    new_owner_user_id: str,
    checker: PermissionChecker | None = None,
    event_bus: Any | None = None,
) -> CommunityMembership:
    """Transfer community ownership to another active member (requires community:owner)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:owner", community.id, checker)

    if actor.id == new_owner_user_id:
        raise ValueError("Cannot transfer ownership to yourself.")

    target_membership = repo.get_membership(community.id, new_owner_user_id)
    if target_membership is None or target_membership.status != "active":
        raise LookupError("Target member must be an active member to receive ownership.")

    actor_membership = repo.get_membership(community.id, actor.id)
    if actor_membership:
        actor_membership.role = "admin"
        repo.save_membership(actor_membership)

    target_membership.role = "owner"
    repo.save_membership(target_membership)
    repo.db.commit()
    repo.db.refresh(target_membership)

    _emit_event(
        event_bus,
        "community.role_changed",
        actor.id,
        {
            "community_id": community.id,
            "target_user_id": new_owner_user_id,
            "old_role": "member",
            "new_role": "owner",
        },
    )
    return target_membership


def ban_member(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_checker: Any,
    target_or_slug: Any,
    target_user_id: str | None = None,
    checker: PermissionChecker | None = None,
    event_bus: Any | None = None,
) -> CommunityMembership:
    """Ban a member (requires community:moderate; cannot ban an owner)."""
    if hasattr(slug_or_checker, "has_permission"):
        real_checker = slug_or_checker
        slug_or_id = str(target_or_slug)
        real_target_user_id = str(target_user_id)
    else:
        slug_or_id = str(slug_or_checker)
        real_target_user_id = str(target_or_slug)
        real_checker = checker

    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, real_checker)

    membership = repo.get_membership(community.id, real_target_user_id)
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

    _emit_event(
        event_bus,
        "community.banned",
        actor.id,
        {"community_id": community.id, "target_user_id": real_target_user_id},
    )
    return membership


def unban_member(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_checker: Any,
    target_or_slug: Any,
    target_user_id: str | None = None,
    checker: PermissionChecker | None = None,
) -> CommunityMembership:
    """Unban a previously banned member (requires community:moderate)."""
    if hasattr(slug_or_checker, "has_permission"):
        real_checker = slug_or_checker
        slug_or_id = str(target_or_slug)
        real_target_user_id = str(target_user_id)
    else:
        slug_or_id = str(slug_or_checker)
        real_target_user_id = str(target_or_slug)
        real_checker = checker

    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, real_checker)

    membership = repo.get_membership(community.id, real_target_user_id)
    if membership is None or membership.status != "banned":
        raise LookupError("Banned membership not found.")

    membership.status = "left"
    repo.save_membership(membership)
    repo.db.commit()
    repo.db.refresh(membership)
    return membership


# ---------------------------------------------------------------------------
# Community Rules
# ---------------------------------------------------------------------------

def list_community_rules(repo: CommunityRepository, slug_or_id: str) -> list[CommunityRule]:
    community = _require_community(repo, slug_or_id)
    return repo.list_rules(community.id)


def add_community_rule(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_checker: Any,
    slug_or_none: Any = None,
    *,
    title: str = "",
    description: str = "",
    checker: PermissionChecker | None = None,
) -> CommunityRule:
    """Add a rule to a community (requires community:admin)."""
    if hasattr(slug_or_checker, "has_permission"):
        real_checker = slug_or_checker
        slug_or_id = str(slug_or_none)
    else:
        slug_or_id = str(slug_or_checker)
        real_checker = checker

    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:admin", community.id, real_checker)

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


def update_community_rule(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    rule_id: str,
    *,
    title: str | None = None,
    description: str | None = None,
    position: int | None = None,
    checker: PermissionChecker | None = None,
) -> CommunityRule:
    """Update a rule (requires community:admin)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:admin", community.id, checker)

    rule = repo.get_rule(community.id, rule_id)
    if not rule:
        raise LookupError("Rule not found.")

    if title is not None:
        rule.title = title.strip()
    if description is not None:
        rule.description = description.strip()
    if position is not None:
        rule.position = position

    repo.update_rule(rule)
    repo.db.commit()
    repo.db.refresh(rule)
    return rule


def delete_community_rule(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    rule_id: str,
    checker: PermissionChecker | None = None,
) -> bool:
    """Delete a rule (requires community:admin)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:admin", community.id, checker)

    deleted = repo.delete_rule(community.id, rule_id)
    repo.db.commit()
    return deleted


# ---------------------------------------------------------------------------
# Moderation & Reports
# ---------------------------------------------------------------------------

def create_report(
    repo: CommunityRepository,
    reporter: CurrentUser,
    slug_or_id: str,
    *,
    target_type: str,
    target_id: str,
    reason: str,
) -> CommunityReport:
    """User submits a moderation report."""
    community = _require_community(repo, slug_or_id)
    report = CommunityReport(
        community_id=community.id,
        reporter_user_id=reporter.id,
        target_type=target_type,
        target_id=target_id,
        reason=reason.strip(),
        status="open",
    )
    repo.create_report(report)
    repo.db.commit()
    repo.db.refresh(report)
    return report


def list_reports(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    *,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
    checker: PermissionChecker | None = None,
) -> list[CommunityReport]:
    """List reports in moderator queue (requires community:moderate)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, checker)
    return repo.list_reports(community.id, status=status, limit=limit, offset=offset)


def resolve_report(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    report_id: str,
    *,
    status: str,
    resolution_note: str | None = None,
    checker: PermissionChecker | None = None,
) -> CommunityReport:
    """Resolve or dismiss a moderation report (requires community:moderate)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, checker)

    report = repo.get_report(community.id, report_id)
    if not report:
        raise LookupError("Report not found.")

    report.status = status
    report.resolved_by_user_id = actor.id
    report.resolution_note = resolution_note
    report.resolved_at = _utcnow()
    repo.update_report(report)

    action = CommunityModerationAction(
        community_id=community.id,
        actor_user_id=actor.id,
        target_type="report",
        target_id=report.id,
        action=f"report_{status}",
        reason=resolution_note,
    )
    repo.log_moderation_action(action)
    repo.db.commit()
    repo.db.refresh(report)
    return report


def list_moderation_actions(
    repo: CommunityRepository,
    actor: CurrentUser,
    slug_or_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
    checker: PermissionChecker | None = None,
) -> list[CommunityModerationAction]:
    """View moderation action log (requires community:moderate)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, checker)
    return repo.list_moderation_actions(community.id, limit=limit, offset=offset)


def remove_post_from_community(
    repo: CommunityRepository,
    actor: CurrentUser,
    post_service: PostServiceProtocol,
    slug_or_id: str,
    post_id: str,
    *,
    reason: str | None = None,
    checker: PermissionChecker | None = None,
    event_bus: Any | None = None,
) -> bool:
    """Remove a post from the community via Person 1's PostService moderation call (requires community:moderate)."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, actor, "community:moderate", community.id, checker)

    # Call canonical PostService moderation method
    # TODO(contract: posts_interface v1): Calls PostService.remove_post_from_community
    if hasattr(post_service, "remove_post_from_community"):
        post_service.remove_post_from_community(
            community_id=community.id,
            post_id=post_id,
            moderator_id=actor.id,
            reason=reason,
        )

    # Log action
    action = CommunityModerationAction(
        community_id=community.id,
        actor_user_id=actor.id,
        target_type="post",
        target_id=post_id,
        action="remove_post",
        reason=reason,
    )
    repo.log_moderation_action(action)
    repo.db.commit()

    _emit_event(
        event_bus,
        "community.post_removed",
        actor.id,
        {"community_id": community.id, "post_id": post_id, "reason": reason},
    )
    return True


# ---------------------------------------------------------------------------
# Community Feed Integration (Person 1 Canonical PostService)
# ---------------------------------------------------------------------------

def get_community_feed(
    repo: CommunityRepository,
    post_service: PostServiceProtocol,
    slug_or_id: str,
    *,
    viewer: CurrentUser | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> list[CanonicalPostDTO]:
    """Retrieve community posts via Person 1's PostService with visibility check."""
    community = _require_community(repo, slug_or_id)
    membership = repo.get_membership(community.id, viewer.id) if viewer else None

    if membership and membership.status == "banned":
        raise PermissionError("You are banned from this community.")

    if community.access_type in ("private", "restricted"):
        if not membership or membership.status != "active":
            raise PermissionError("Access to this feed requires active community membership.")

    # Call PostService.list_posts_by_source('community', id, cursor, viewer)
    # TODO(contract: posts_interface v1): Uses Person 1 canonical post feed
    if hasattr(post_service, "list_posts_by_source"):
        return post_service.list_posts_by_source(
            "community",
            community.id,
            cursor=cursor,
            limit=limit,
            viewer=viewer,  # type: ignore
        )
    return post_service.list_community_posts(
        community.id,
        viewer_id=viewer.id if viewer else None,
        limit=limit,
    )


def create_community_post(
    repo: CommunityRepository,
    post_service: PostServiceProtocol,
    slug_or_id: str,
    *,
    author: AuthenticatedUser,
    content: str,
    location_label: str | None = None,
    media_url: str | None = None,
    checker: PermissionChecker | None = None,
) -> CanonicalPostDTO:
    """Create a post inside a community using Person 1's PostService. Never creates a duplicate post table."""
    community = _require_community(repo, slug_or_id)
    _check_permission(repo, author, "community:participate", community.id, checker)

    # TODO(contract: posts_interface v1): Uses PostService.create_post with source_type='community'
    if hasattr(post_service, "create_post"):
        return post_service.create_post(
            source_type="community",
            source_id=community.id,
            author=author,
            content=content,
            visibility="community",
            location_label=location_label or author.ward_label,
            media_url=media_url,
        )
    return post_service.create_community_post(
        community_id=community.id,
        author=author,
        content=content,
        visibility="community",
        location_label=location_label or author.ward_label,
        media_url=media_url,
    )
