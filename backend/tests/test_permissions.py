from dataclasses import dataclass
from typing import Any

import pytest
from fastapi import APIRouter, Depends

from app.api.deps import require_permission, require_role
from app.core.permissions import (
    PlatformRole,
    has_permission,
    permission_registry,
    register_permission_provider,
)
from app.main import app
from app.models.user import User, UserStatus


@pytest.mark.parametrize(
    ("role", "expected_granted", "expected_denied"),
    [
        (PlatformRole.USER, "posts:create", "posts:moderate"),
        (PlatformRole.MODERATOR, "posts:moderate", "users:write"),
        (PlatformRole.ADMIN, "users:write", "notices:publish"),
        (PlatformRole.NOTICE_EDITOR, "notices:edit", "notices:review"),
        (PlatformRole.NOTICE_REVIEWER, "notices:review", "notices:publish"),
        (PlatformRole.NOTICE_PUBLISHER, "notices:publish", "notices:edit"),
        (PlatformRole.SUPER_ADMIN, "anything:custom", None),
    ],
)
def test_platform_roles_permissions_matrix(
    make_role_user,
    role: PlatformRole,
    expected_granted: str,
    expected_denied: str | None,
) -> None:
    user = make_role_user(role)
    assert has_permission(user, expected_granted) is True
    if expected_denied is not None:
        assert has_permission(user, expected_denied) is False


def test_suspended_user_never_has_permission(make_role_user) -> None:
    admin = make_role_user(PlatformRole.ADMIN, status=UserStatus.SUSPENDED)
    assert has_permission(admin, "users:write") is False


def test_permission_provider_registry_for_scoped_resources(make_user) -> None:
    @dataclass
    class FakeCommunity:
        id: str
        owner_id: str
        moderator_ids: set[str]
        resource_type: str = "community"

    class FakeCommunityPermissionProvider:
        def has_permission(self, user: User, permission: str, resource: Any) -> bool:
            if not isinstance(resource, FakeCommunity):
                return False
            uid = str(user.id)
            if permission == "community:manage":
                return uid == resource.owner_id
            if permission == "community:moderate":
                return uid == resource.owner_id or uid in resource.moderator_ids
            return False

    owner = make_user()
    mod = make_user()
    outsider = make_user()
    community = FakeCommunity(
        id="comm-1",
        owner_id=str(owner.id),
        moderator_ids={str(mod.id)},
    )

    provider = FakeCommunityPermissionProvider()
    register_permission_provider("community", provider)
    try:
        assert has_permission(owner, "community:manage", resource=community) is True
        assert has_permission(mod, "community:manage", resource=community) is False
        assert has_permission(mod, "community:moderate", resource=community) is True
        assert has_permission(outsider, "community:moderate", resource=community) is False
    finally:
        permission_registry.unregister("community", provider)


def test_require_role_and_require_permission_dependencies(
    client,
    make_role_user,
    auth_headers,
) -> None:
    test_router = APIRouter(prefix="/_test_rbac")

    @test_router.get("/pub", dependencies=[Depends(require_role(PlatformRole.NOTICE_PUBLISHER))])
    def _pub_only() -> dict[str, bool]:
        return {"ok": True}

    @test_router.get("/review", dependencies=[Depends(require_permission("notices:review"))])
    def _review_only() -> dict[str, bool]:
        return {"ok": True}

    app.include_router(test_router)
    try:
        editor = make_role_user(PlatformRole.NOTICE_EDITOR)
        reviewer = make_role_user(PlatformRole.NOTICE_REVIEWER)
        publisher = make_role_user(PlatformRole.NOTICE_PUBLISHER)
        super_admin = make_role_user(PlatformRole.SUPER_ADMIN)

        assert client.get("/_test_rbac/pub", headers=auth_headers(editor)).status_code == 403
        assert client.get("/_test_rbac/pub", headers=auth_headers(publisher)).status_code == 200
        assert client.get("/_test_rbac/pub", headers=auth_headers(super_admin)).status_code == 200

        assert client.get("/_test_rbac/review", headers=auth_headers(editor)).status_code == 403
        assert client.get("/_test_rbac/review", headers=auth_headers(reviewer)).status_code == 200
    finally:
        app.routes[:] = [r for r in app.routes if not getattr(r, "path", "").startswith("/_test_rbac")]
