"""CommunityPermissionProvider conforming to Person 1's PermissionProvider registry.

TODO(contract: auth v1): Register this provider in Person 1's central
permission registry during integration.
"""

from __future__ import annotations

from app.modules.communities.repository import CommunityRepository


_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "owner": {
        "community:owner",
        "community:admin",
        "community:moderate",
        "community:participate",
    },
    "admin": {
        "community:admin",
        "community:moderate",
        "community:participate",
    },
    "moderator": {
        "community:moderate",
        "community:participate",
    },
    "member": {
        "community:participate",
    },
}


class CommunityPermissionProvider:
    """Resolves community-scoped permissions for a user."""

    namespace: str = "community"

    def __init__(self, repo: CommunityRepository) -> None:
        self.repo = repo

    def get_permissions(
        self,
        user_id: str,
        *,
        resource_id: str | None = None,
    ) -> set[str]:
        if not resource_id:
            return set()
        membership = self.repo.get_membership(resource_id, user_id)
        if membership is None or membership.status != "active":
            return set()
        return set(_ROLE_PERMISSIONS.get(membership.role, set()))
