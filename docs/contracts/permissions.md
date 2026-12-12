# Permissions & RBAC Contract (v1)

> **Owner:** Person 1 (Core Backend & Integration)  
> **Status:** Final v1 (`p1/phase2-auth-integration`)  
> **Consumers:** Person 2 (Communities / Engagement), Person 3 (AI / Government Services)

---

## 1. Platform Roles (`backend.app.models.user.UserRole`)

- `citizen`
- `ward_official`
- `municipality_admin`
- `super_admin` (wildcard `"*"` permission)

---

## 2. Permission Check API (`backend.app.core.permissions`)

```python
has_permission(user: User | None, permission: str, resource: Any = None) -> bool
```

Evaluation order (default-deny):
1. If `user is None` or `not user.is_active`, returns `False`.
2. Checks `ROLE_PERMISSIONS[user.role]` (`super_admin` has `"*"`). If granted, returns `True`.
3. If `resource is not None`, resolves `resource_type` and queries registered `PermissionProvider`s for that `resource_type` (plus `"*"`). Returns `True` if any provider returns `True`.
4. Otherwise returns `False`.

---

## 3. Scoped Resource Hook for Person 2 (`PermissionProvider`)

```python
from backend.app.core.permissions import PermissionProvider, register_permission_provider

class CommunityPermissionProvider:
    def has_permission(self, user: User, permission: str, resource: Any) -> bool:
        ...

register_permission_provider("community", CommunityPermissionProvider())
```
