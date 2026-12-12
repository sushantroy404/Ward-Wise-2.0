# Permissions & RBAC Contract (v1)

> **Owner:** Person 1 (Core Backend & Integration)  
> **Status:** Final v1 (`p1/phase2-auth`)  
> **Consumers:** Person 2 (Communities / Engagement), Person 3 (AI / Government Services)

---

## 1. Platform Roles (`app.core.permissions.PlatformRole`)

- `user` (default citizen account)
- `moderator`
- `admin`
- `notice_editor`
- `notice_reviewer`
- `notice_publisher`
- `super_admin` (wildcard `"*"` permission)

---

## 2. Permission Check API (`app.core.permissions`)

```python
has_permission(user: User | None, permission: str, resource: Any = None) -> bool
```

Evaluation order:
1. If `user is None` or `user.status != "active"`, returns `False`.
2. Checks `ROLE_PERMISSIONS[PlatformRole(user.role)]` (`super_admin` has `"*"`). If granted at platform level, returns `True`.
3. If `resource is not None`, resolves `resource_type` (via `resource["resource_type"]`, `resource.resource_type`, or `type(resource).__name__.lower()`) and queries all `PermissionProvider`s registered for that `resource_type` (plus `"*"`). Returns `True` if any provider returns `True`.
4. Otherwise returns `False`.

---

## 3. FastAPI Dependencies (`app.api.deps`)

- `require_permission(permission: str, resource_loader: Callable | None = None)`
  - Checks `has_permission(current_user, permission, resource)` on `get_current_active_user`.
  - Raises `403 Forbidden` if denied.
- `require_role(*roles: str | PlatformRole, allow_super_admin: bool = True)`
  - Checks `current_user.role` against `roles` (plus `super_admin` when `allow_super_admin=True`).
  - Raises `403 Forbidden` if denied.

---

## 4. Scoped Resource Hook for Person 2 (`PermissionProvider`)

Person 2 can register community-level role checks (e.g. community `owner`, `admin`, `moderator`) **without editing P1 files**:

```python
from typing import Any
from app.core.permissions import PermissionProvider, register_permission_provider
from app.models.user import User

class CommunityPermissionProvider:
    def has_permission(self, user: User, permission: str, resource: Any) -> bool:
        # Check community membership/role for `user` on `resource`
        ...

# Register during app startup / module initialization
register_permission_provider("community", CommunityPermissionProvider())
```

The `resource` passed to `has_permission(user, permission, resource=community)` should either define `resource_type = "community"` or have class name `Community` (resolved to `"community"`).
