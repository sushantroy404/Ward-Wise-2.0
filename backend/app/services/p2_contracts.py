"""Contract stubs for Person 1 (Core Backend / Integration Owner) dependencies.

Person 2 (Communities & Engagement) must not duplicate auth, user, post,
storage, job, or shared DB/config infrastructure. When Person 1's modules are
landed and documented in ``docs/contracts/``, replace each stub import/fallback
marked with ``TODO(contract: <name> v1)`` with the canonical Person 1 symbol.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol
from collections.abc import Generator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import DeclarativeBase, Session


# ---------------------------------------------------------------------------
# TODO(contract: db_base v1)
# Replace with: from app.db.base import Base
# ---------------------------------------------------------------------------
class Base(DeclarativeBase):
    """Fallback SQLAlchemy DeclarativeBase until Person 1 lands app.db.base."""


# ---------------------------------------------------------------------------
# TODO(contract: db_session v1)
# Replace with: from app.api.deps import get_db
# ---------------------------------------------------------------------------
def get_db() -> Generator[Session, None, None]:
    """Stub DB session dependency. Override in tests or wire to Person 1 get_db."""
    raise RuntimeError(
        "TODO(contract: db_session v1): Person 1 get_db dependency is not wired yet."
    )


# ---------------------------------------------------------------------------
# TODO(contract: auth_user v1)
# Replace with: from app.api.deps import get_current_user, get_optional_user
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class AuthenticatedUser:
    """Canonical authenticated user projection expected from Person 1 auth."""

    id: str
    name: str
    email: str | None = None
    avatar_url: str | None = None
    province: str | None = None
    ward_label: str | None = None
    role: str = "citizen"
    is_active: bool = True


def get_current_user(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    x_user_name: str | None = Header(default=None, alias="X-User-Name"),
    x_user_role: str | None = Header(default=None, alias="X-User-Role"),
) -> AuthenticatedUser:
    """Stub auth dependency reading X-User-* headers until Person 1 JWT auth lands.

    TODO(contract: auth_user v1): Replace with Person 1's JWT-backed
    ``get_current_user`` dependency.
    """
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required (stub expects X-User-Id header).",
        )
    return AuthenticatedUser(
        id=x_user_id,
        name=x_user_name or f"User {x_user_id}",
        role=x_user_role or "citizen",
    )


def get_optional_user(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
    x_user_name: str | None = Header(default=None, alias="X-User-Name"),
    x_user_role: str | None = Header(default=None, alias="X-User-Role"),
) -> AuthenticatedUser | None:
    """Optional auth dependency for public read endpoints (Explore, Search, etc.).

    TODO(contract: auth_user v1): Replace with Person 1's ``get_optional_user``.
    """
    if not x_user_id:
        return None
    return AuthenticatedUser(
        id=x_user_id,
        name=x_user_name or f"User {x_user_id}",
        role=x_user_role or "citizen",
    )


# ---------------------------------------------------------------------------
# TODO(contract: user_lookup v1)
# Replace with: from app.services.users import UserLookupService, UserProfileDTO
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class UserSearchResultDTO:
    id: str
    name: str
    avatar_url: str | None = None
    ward_label: str | None = None
    role: str = "citizen"


class UserLookupProtocol(Protocol):
    """Protocol for Person 1 user search/lookup contract."""

    def search_users(self, query: str, *, limit: int = 10) -> list[UserSearchResultDTO]: ...


class StubUserLookupService:
    def __init__(self) -> None:
        self._users: list[UserSearchResultDTO] = [
            UserSearchResultDTO(id="u-ward-chair", name="Ward Chairperson Ram", ward_label="Ward 4", role="official"),
            UserSearchResultDTO(id="u-civic-lead", name="Sita Sharma", ward_label="Ward 3", role="citizen"),
        ]

    def seed(self, users: list[UserSearchResultDTO]) -> None:
        self._users = list(users)

    def search_users(self, query: str, *, limit: int = 10) -> list[UserSearchResultDTO]:
        q = query.strip().lower()
        if not q:
            return []
        return [
            u
            for u in self._users
            if q in u.name.lower() or (u.ward_label and q in u.ward_label.lower())
        ][:limit]


_stub_user_lookup = StubUserLookupService()


def get_user_lookup_service() -> UserLookupProtocol:
    return _stub_user_lookup


# ---------------------------------------------------------------------------
# TODO(contract: posts_interface v1)
# Replace with: from app.services.posts import PostServiceProtocol, PostRecord
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class CanonicalPostDTO:
    """Projection matching frontend PostData and Person 1's canonical post interface."""

    id: str
    author_id: str
    author_name: str
    author_avatar_url: str | None
    community_id: str | None
    community_name: str | None
    community_slug: str | None
    created_at: datetime
    location_label: str | None
    visibility: str
    content: str
    media_type: str | None = None
    media_url: str | None = None
    media_alt: str | None = None
    like_count: int = 0
    comment_count: int = 0
    share_count: int = 0
    is_liked: bool = False
    is_saved: bool = False
    category: str | None = None
    province: str | None = None


class PostServiceProtocol(Protocol):
    """Canonical post interface owned by Person 1.

    TODO(contract: posts_interface v1): Implement/inject via Person 1's post service.
    """

    def list_community_posts(
        self,
        community_id: str,
        *,
        viewer_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[CanonicalPostDTO]: ...

    def list_posts_by_source(
        self,
        source_type: str,
        source_id: str,
        *,
        cursor: str | None = None,
        limit: int = 20,
        viewer: AuthenticatedUser | None = None,
    ) -> list[CanonicalPostDTO]: ...

    def create_community_post(
        self,
        *,
        community_id: str,
        author: AuthenticatedUser,
        content: str,
        visibility: str = "community",
        location_label: str | None = None,
        media_url: str | None = None,
    ) -> CanonicalPostDTO: ...

    def create_post(
        self,
        *,
        source_type: str,
        source_id: str,
        author: AuthenticatedUser,
        content: str,
        visibility: str = "community",
        location_label: str | None = None,
        media_url: str | None = None,
    ) -> CanonicalPostDTO: ...

    def remove_post_from_community(
        self,
        community_id: str,
        post_id: str,
        *,
        moderator_id: str,
        reason: str | None = None,
    ) -> bool: ...

    def search_posts(
        self,
        query: str,
        *,
        category: str | None = None,
        province: str | None = None,
        limit: int = 20,
    ) -> list[CanonicalPostDTO]: ...


class StubPostService:
    """In-memory stub for Person 1's canonical post service.

    TODO(contract: posts_interface v1): Replace with Person 1's PostService.
    """

    def __init__(self) -> None:
        self._posts: list[CanonicalPostDTO] = []

    def seed(self, posts: list[CanonicalPostDTO]) -> None:
        self._posts = list(posts)

    def list_community_posts(
        self,
        community_id: str,
        *,
        viewer_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[CanonicalPostDTO]:
        matching = [p for p in self._posts if p.community_id == community_id]
        return matching[offset : offset + limit]

    def list_posts_by_source(
        self,
        source_type: str,
        source_id: str,
        *,
        cursor: str | None = None,
        limit: int = 20,
        viewer: AuthenticatedUser | None = None,
    ) -> list[CanonicalPostDTO]:
        if source_type == "community":
            return self.list_community_posts(
                source_id, viewer_id=viewer.id if viewer else None, limit=limit
            )
        if source_type == "government_notice":
            return [
                p
                for p in self._posts
                if (
                    p.category == "government_notice"
                    or p.community_id == source_id
                    or "government" in (p.category or "")
                )
            ][:limit]
        return []

    def create_community_post(
        self,
        *,
        community_id: str,
        author: AuthenticatedUser,
        content: str,
        visibility: str = "community",
        location_label: str | None = None,
        media_url: str | None = None,
    ) -> CanonicalPostDTO:
        post = CanonicalPostDTO(
            id=f"post-stub-{len(self._posts) + 1}",
            author_id=author.id,
            author_name=author.name,
            author_avatar_url=author.avatar_url,
            community_id=community_id,
            community_name=None,
            community_slug=None,
            created_at=datetime.now(timezone.utc),
            location_label=location_label or author.ward_label,
            visibility=visibility,
            content=content,
            media_type="image" if media_url else None,
            media_url=media_url,
            media_alt="Post attachment" if media_url else None,
        )
        self._posts.insert(0, post)
        return post

    def create_post(
        self,
        *,
        source_type: str,
        source_id: str,
        author: AuthenticatedUser,
        content: str,
        visibility: str = "community",
        location_label: str | None = None,
        media_url: str | None = None,
    ) -> CanonicalPostDTO:
        if source_type == "community":
            return self.create_community_post(
                community_id=source_id,
                author=author,
                content=content,
                visibility=visibility,
                location_label=location_label,
                media_url=media_url,
            )
        raise ValueError(f"Unsupported source_type: {source_type}")

    def remove_post_from_community(
        self,
        community_id: str,
        post_id: str,
        *,
        moderator_id: str,
        reason: str | None = None,
    ) -> bool:
        for idx, post in enumerate(self._posts):
            if post.id == post_id and post.community_id == community_id:
                self._posts.pop(idx)
                return True
        return False

    def search_posts(
        self,
        query: str,
        *,
        category: str | None = None,
        province: str | None = None,
        limit: int = 20,
    ) -> list[CanonicalPostDTO]:
        q = query.strip().lower()
        results: list[CanonicalPostDTO] = []
        for post in self._posts:
            if category and category != "all" and post.category != category:
                continue
            if province and post.province != province:
                continue
            haystack = " ".join(
                filter(
                    None,
                    [post.content, post.author_name, post.location_label, post.community_name],
                )
            ).lower()
            if q and q not in haystack:
                continue
            results.append(post)
            if len(results) >= limit:
                break
        return results


_stub_post_service = StubPostService()


def get_post_service() -> PostServiceProtocol:
    """FastAPI dependency returning Person 1's post service (stubbed).

    TODO(contract: posts_interface v1): Wire to Person 1's PostService provider.
    """
    return _stub_post_service


# ---------------------------------------------------------------------------
# TODO(contract: notification_dispatcher v1)
# Replace with: from app.workers.notifications import enqueue_notification_delivery
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class NotificationDeliveryEvent:
    notification_id: str
    recipient_user_id: str
    category: str
    channel: str = "in_app"
    payload: dict[str, Any] = field(default_factory=dict)


class NotificationDispatcherProtocol(Protocol):
    """Protocol for Person 1's async job/notification delivery infrastructure."""

    def dispatch(self, event: NotificationDeliveryEvent) -> None: ...


class StubNotificationDispatcher:
    """No-op recorder stub for Person 1's async notification delivery worker.

    TODO(contract: notification_dispatcher v1): Replace with Person 1's
    background job queue / push-email dispatcher.
    """

    def __init__(self) -> None:
        self.dispatched: list[NotificationDeliveryEvent] = []

    def dispatch(self, event: NotificationDeliveryEvent) -> None:
        self.dispatched.append(event)


_stub_dispatcher = StubNotificationDispatcher()


def get_notification_dispatcher() -> NotificationDispatcherProtocol:
    """TODO(contract: notification_dispatcher v1): Wire to Person 1 job infra."""
    return _stub_dispatcher


# ---------------------------------------------------------------------------
# TODO(contract: storage_service v1)
# Replace with: from app.services.storage import get_storage_service
# ---------------------------------------------------------------------------
class StorageServiceProtocol(Protocol):
    """Protocol for Person 1's media/upload storage service."""

    def resolve_public_url(self, key: str | None) -> str | None: ...


class StubStorageService:
    """TODO(contract: storage_service v1): Replace with Person 1 storage service."""

    def resolve_public_url(self, key: str | None) -> str | None:
        return key


def get_storage_service() -> StorageServiceProtocol:
    return StubStorageService()
