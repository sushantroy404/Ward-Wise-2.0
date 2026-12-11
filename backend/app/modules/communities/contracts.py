"""Auth and Permission contract protocols for Person 2 Communities module.

TODO(contract: auth v1): Replace these Protocols with imports from Person 1's
canonical auth/permission contract once landed.
"""

from __future__ import annotations

from typing import Protocol


class CurrentUser(Protocol):
    """Canonical authenticated user projection expected from Person 1."""

    id: str
    name: str
    avatar_url: str | None
    ward_label: str | None
    role: str


class PermissionChecker(Protocol):
    """Canonical permission check callable/service expected from Person 1."""

    def has_permission(
        self,
        user: CurrentUser,
        permission: str,
        *,
        resource_id: str | None = None,
    ) -> bool: ...


class PermissionProvider(Protocol):
    """Registry interface for module-level permission providers (registered by P1)."""

    namespace: str

    def get_permissions(
        self,
        user_id: str,
        *,
        resource_id: str | None = None,
    ) -> set[str]: ...
