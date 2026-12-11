"""Permission provider and visibility hooks for the Community domain.

Implements:
1. CommunityPermissionProvider: Conforms to the permission registry interface
   to check community permissions (e.g., community.manage, community.moderate, community.post).
2. CommunityVisibilityChecker: Conforms to SourceVisibilityChecker protocol in
   backend.app.services.visibility_resolver for source_type='community'.
"""

from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.communities.models import (
    CommunityMemberRole,
    CommunityMembershipStatus,
    CommunityVisibility,
)
from backend.app.modules.communities.repository import CommunityRepository


class CommunityPermissionProvider:
    """Domain permission provider for community-level authorization.

    Can be registered by Person 1 into the central permission/auth registry.
    TODO(contract: auth vN): Register with central auth/permission registry when landed by P1.
    """

    def __init__(self, repo_factory=CommunityRepository) -> None:
        self.repo_factory = repo_factory

    async def has_permission(
        self,
        db: AsyncSession,
        user: Any,
        permission: str,
        resource_id: Optional[str] = None,
    ) -> bool:
        """Check if user has a specific community permission on resource_id (community_id)."""
        if not user or not resource_id:
            return False

        # System admins / moderators override community restrictions
        user_role = getattr(user, "role", None)
        role_val = getattr(user_role, "value", str(user_role)).lower() if user_role else ""
        if role_val in {"admin", "superadmin"}:
            return True

        user_id = str(getattr(user, "id", ""))
        repo = self.repo_factory(db)
        membership = await repo.get_membership(resource_id, user_id)
        if not membership or membership.status != CommunityMembershipStatus.ACTIVE:
            return False

        # Role-based community permissions
        if permission in {"community.view", "community.read"}:
            return True

        if permission in {"community.post", "community.comment"}:
            return membership.role in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
                CommunityMemberRole.MODERATOR,
                CommunityMemberRole.MEMBER,
            }

        if permission in {"community.moderate", "community.ban_user"}:
            return membership.role in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
                CommunityMemberRole.MODERATOR,
            }

        if permission in {"community.manage", "community.update", "community.rules"}:
            return membership.role in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }

        if permission in {"community.transfer_ownership", "community.delete"}:
            return membership.role == CommunityMemberRole.OWNER

        return False


async def check_community_visibility(
    db: AsyncSession,
    source_id: str,
    viewer: Optional[Any],
    post: Optional[Any] = None,
) -> bool:
    """SourceVisibilityChecker callback for source_type='community'.

    Registered with `visibility_resolver.register("community", check_community_visibility)`.
    Returns True if:
    - Community is PUBLIC.
    - Viewer is a system admin/superadmin/moderator.
    - Community is PRIVATE or RESTRICTED and viewer is an ACTIVE member.
    """
    repo = CommunityRepository(db)
    community = await repo.get_by_id(source_id)
    if not community:
        return False

    if community.visibility == CommunityVisibility.PUBLIC:
        return True

    if not viewer:
        return False

    # Check system admin role
    viewer_role = getattr(viewer, "role", None)
    role_val = getattr(viewer_role, "value", str(viewer_role)).lower() if viewer_role else ""
    if role_val in {"admin", "superadmin", "moderator"}:
        return True

    viewer_id = str(getattr(viewer, "id", ""))
    membership = await repo.get_membership(source_id, viewer_id)
    if membership and membership.status == CommunityMembershipStatus.ACTIVE:
        return True

    return False


def register_community_visibility() -> None:
    """Helper function to register community visibility check with global resolver."""
    try:
        from backend.app.services.visibility_resolver import visibility_resolver
        visibility_resolver.register("community", check_community_visibility)
    except ImportError:
        pass
