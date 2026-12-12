from collections import defaultdict
from enum import StrEnum
from typing import Any, Protocol, runtime_checkable

from app.models.user import User, UserStatus


class PlatformRole(StrEnum):
    USER = "user"
    MODERATOR = "moderator"
    ADMIN = "admin"
    NOTICE_EDITOR = "notice_editor"
    NOTICE_REVIEWER = "notice_reviewer"
    NOTICE_PUBLISHER = "notice_publisher"
    SUPER_ADMIN = "super_admin"


ALL_PLATFORM_ROLES: frozenset[str] = frozenset(role.value for role in PlatformRole)

# Canonical platform-level permission matrix.
# Resource-scoped permissions (e.g., community owner/admin/moderator) are
# evaluated via registered PermissionProvider instances when `resource` is passed.
ROLE_PERMISSIONS: dict[PlatformRole, frozenset[str]] = {
    PlatformRole.USER: frozenset(
        {
            "posts:create",
            "posts:read",
            "comments:create",
            "reactions:write",
            "saved_posts:write",
        }
    ),
    PlatformRole.MODERATOR: frozenset(
        {
            "posts:create",
            "posts:read",
            "posts:moderate",
            "comments:create",
            "comments:moderate",
            "reactions:write",
            "saved_posts:write",
            "users:read",
            "users:moderate",
        }
    ),
    PlatformRole.ADMIN: frozenset(
        {
            "posts:create",
            "posts:read",
            "posts:moderate",
            "comments:create",
            "comments:moderate",
            "reactions:write",
            "saved_posts:write",
            "users:read",
            "users:write",
            "users:moderate",
            "communities:moderate",
            "notices:read",
        }
    ),
    PlatformRole.NOTICE_EDITOR: frozenset(
        {
            "posts:create",
            "posts:read",
            "comments:create",
            "reactions:write",
            "saved_posts:write",
            "notices:read",
            "notices:create",
            "notices:edit",
        }
    ),
    PlatformRole.NOTICE_REVIEWER: frozenset(
        {
            "posts:create",
            "posts:read",
            "comments:create",
            "reactions:write",
            "saved_posts:write",
            "notices:read",
            "notices:review",
        }
    ),
    PlatformRole.NOTICE_PUBLISHER: frozenset(
        {
            "posts:create",
            "posts:read",
            "comments:create",
            "reactions:write",
            "saved_posts:write",
            "notices:read",
            "notices:publish",
        }
    ),
    PlatformRole.SUPER_ADMIN: frozenset({"*"}),
}


@runtime_checkable
class PermissionProvider(Protocol):
    """Protocol for scoped resource permission providers (e.g., communities)."""

    def has_permission(self, user: User, permission: str, resource: Any) -> bool:
        """Return True if `user` is granted `permission` on `resource`."""
        ...


class PermissionProviderRegistry:
    """Registry allowing domain modules (e.g., P2 communities) to hook scoped checks."""

    def __init__(self) -> None:
        self._providers: dict[str, list[PermissionProvider]] = defaultdict(list)

    def register(self, resource_type: str, provider: PermissionProvider) -> None:
        key = resource_type.strip().lower()
        if provider not in self._providers[key]:
            self._providers[key].append(provider)

    def unregister(self, resource_type: str, provider: PermissionProvider | None = None) -> None:
        key = resource_type.strip().lower()
        if provider is None:
            self._providers.pop(key, None)
            return
        if key in self._providers:
            self._providers[key] = [p for p in self._providers[key] if p is not provider]
            if not self._providers[key]:
                del self._providers[key]

    def get_providers(self, resource_type: str) -> list[PermissionProvider]:
        key = resource_type.strip().lower()
        return list(self._providers.get(key, [])) + list(self._providers.get("*", []))

    def clear(self) -> None:
        self._providers.clear()


permission_registry = PermissionProviderRegistry()


def register_permission_provider(resource_type: str, provider: PermissionProvider) -> None:
    """Register a scoped PermissionProvider for a resource type (e.g., 'community')."""
    permission_registry.register(resource_type, provider)


def _resolve_resource_type(resource: Any) -> str:
    if isinstance(resource, dict) and "resource_type" in resource:
        return str(resource["resource_type"]).strip().lower()
    explicit = getattr(resource, "resource_type", None)
    if explicit:
        return str(explicit).strip().lower()
    return type(resource).__name__.strip().lower()


def has_platform_permission(user: User, permission: str) -> bool:
    """Check whether a user's platform role grants `permission`."""
    if user.status != UserStatus.ACTIVE:
        return False
    try:
        role = PlatformRole(user.role)
    except ValueError:
        return False

    perms = ROLE_PERMISSIONS.get(role, frozenset())
    return "*" in perms or permission in perms


def has_permission(user: User | None, permission: str, resource: Any = None) -> bool:
    """Check platform permissions and, when `resource` is given, scoped providers."""
    if user is None or user.status != UserStatus.ACTIVE:
        return False

    if has_platform_permission(user, permission):
        return True

    if resource is not None:
        resource_type = _resolve_resource_type(resource)
        for provider in permission_registry.get_providers(resource_type):
            if provider.has_permission(user, permission, resource):
                return True

    return False
