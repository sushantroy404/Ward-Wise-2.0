"""Contract stubs for Person 1 (Core Backend / Integration Owner) dependencies.

Person 2 (Communities & Engagement) must not duplicate auth, user, post,
storage, job, or shared DB/config infrastructure. When Person 1's modules are
landed and documented in ``docs/contracts/``, replace each stub import/fallback
marked with ``TODO(contract: <name> v1)`` with the canonical Person 1 symbol.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Protocol, runtime_checkable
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

    def list_users_by_ward(self, ward_label_or_number: str | int, *, municipality: str | None = None) -> list[str]: ...

    def list_authority_followers(self, authority_id: str) -> list[str]: ...


class StubUserLookupService:
    def __init__(self) -> None:
        self._users: list[UserSearchResultDTO] = [
            UserSearchResultDTO(id="u-ward-chair", name="Ward Chairperson Ram", ward_label="Ward 4", role="official"),
            UserSearchResultDTO(id="u-civic-lead", name="Sita Sharma", ward_label="Ward 3", role="citizen"),
        ]
        self._followers: dict[str, list[str]] = {}

    def seed(self, users: list[UserSearchResultDTO], followers: dict[str, list[str]] | None = None) -> None:
        self._users = list(users)
        if followers:
            self._followers = dict(followers)

    def search_users(self, query: str, *, limit: int = 10) -> list[UserSearchResultDTO]:
        q = query.strip().lower()
        if not q:
            return []
        return [
            u
            for u in self._users
            if q in u.name.lower() or (u.ward_label and q in u.ward_label.lower())
        ][:limit]

    def list_users_by_ward(self, ward_label_or_number: str | int, *, municipality: str | None = None) -> list[str]:
        target = f"ward {ward_label_or_number}".lower() if isinstance(ward_label_or_number, int) else str(ward_label_or_number).lower()
        return [
            u.id
            for u in self._users
            if u.ward_label and (target in u.ward_label.lower() or u.ward_label.lower() in target)
        ]

    def list_authority_followers(self, authority_id: str) -> list[str]:
        return list(self._followers.get(authority_id, []))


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
                and p.visibility not in ("draft", "withdrawn")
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
            if post.visibility in ("draft", "withdrawn"):
                continue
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
# TODO(contract: job_queue v1)
# Replace with: from app.services.jobs import JobQueue, JobDTO
# ---------------------------------------------------------------------------
@dataclass
class JobDTO:
    id: str
    name: str
    payload: dict[str, Any]
    idempotency_key: str | None = None
    status: str = "queued"  # queued, running, completed, failed
    retry_count: int = 0
    max_retries: int = 3
    error: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None


class JobQueueProtocol(Protocol):
    """Protocol for Person 1 background job queue contract."""

    def enqueue(
        self,
        name: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
        delay_seconds: int = 0,
        max_retries: int = 3,
    ) -> str: ...

    def register_handler(
        self,
        name: str,
        handler: Callable[[JobDTO], Any],
    ) -> None: ...

    def process_all(self) -> int: ...

    def process_one(self) -> bool: ...


class InlineJobQueue:
    """In-memory synchronous JobQueue fake conforming to Person 1 contract.

    Supports handler registration, idempotency key deduplication,
    synchronous execution, and retry counter tracking.

    TODO(contract: job_queue v1): Replace with Person 1's distributed Celery/Redis JobQueue.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[[JobDTO], Any]] = {}
        self._jobs: dict[str, JobDTO] = {}
        self._idempotency_index: dict[str, str] = {}
        self._queue: list[str] = []

    def register_handler(self, name: str, handler: Callable[[JobDTO], Any]) -> None:
        self._handlers[name] = handler

    def enqueue(
        self,
        name: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
        delay_seconds: int = 0,
        max_retries: int = 3,
    ) -> str:
        if idempotency_key and idempotency_key in self._idempotency_index:
            existing_id = self._idempotency_index[idempotency_key]
            # Idempotent deduplication: do not re-enqueue completed/existing job
            return existing_id

        job_id = f"job-{uuid.uuid4().hex[:12]}"
        job = JobDTO(
            id=job_id,
            name=name,
            payload=dict(payload),
            idempotency_key=idempotency_key,
            max_retries=max_retries,
        )
        self._jobs[job_id] = job
        if idempotency_key:
            self._idempotency_index[idempotency_key] = job_id
        self._queue.append(job_id)
        return job_id

    def get_job(self, job_id: str) -> JobDTO | None:
        return self._jobs.get(job_id)

    def process_one(self) -> bool:
        if not self._queue:
            return False
        job_id = self._queue.pop(0)
        job = self._jobs[job_id]
        handler = self._handlers.get(job.name)
        if not handler:
            job.status = "failed"
            job.error = f"No handler registered for {job.name}"
            return True

        job.status = "running"
        try:
            handler(job)
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            return True
        except Exception as exc:
            job.retry_count += 1
            job.error = str(exc)
            if job.retry_count <= job.max_retries:
                job.status = "queued"
                self._queue.append(job_id)
            else:
                job.status = "failed"
            return True

    def process_all(self) -> int:
        count = 0
        max_cycles = 100
        cycles = 0
        while self._queue and cycles < max_cycles:
            cycles += 1
            if self.process_one():
                count += 1
        return count


_global_job_queue = InlineJobQueue()


def get_job_queue() -> JobQueueProtocol:
    return _global_job_queue


# ---------------------------------------------------------------------------
# Notification Channel Interfaces
# ---------------------------------------------------------------------------
class NotificationChannelProtocol(Protocol):
    """Protocol for external push / email notification delivery channels."""

    name: str

    def send(
        self,
        recipient_id: str,
        title: str,
        body: str,
        data: dict[str, Any],
    ) -> bool: ...


class PushNotificationChannel:
    """Push notification channel via WebPush / FCM."""

    name = "push"

    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    def send(
        self,
        recipient_id: str,
        title: str,
        body: str,
        data: dict[str, Any],
    ) -> bool:
        self.sent.append({
            "recipient_id": recipient_id,
            "title": title,
            "body": body,
            "data": data,
            "sent_at": datetime.now(timezone.utc),
        })
        return True


class EmailNotificationChannel:
    """Transactional email notification channel."""

    name = "email"

    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    def send(
        self,
        recipient_id: str,
        title: str,
        body: str,
        data: dict[str, Any],
    ) -> bool:
        self.sent.append({
            "recipient_id": recipient_id,
            "title": title,
            "body": body,
            "data": data,
            "sent_at": datetime.now(timezone.utc),
        })
        return True


# ---------------------------------------------------------------------------
# TODO(contract: storage_service v1)
# Replace with: from app.services.storage import get_storage_service
# ---------------------------------------------------------------------------
@dataclass
class StorageFileDTO:
    key: str
    filename: str
    content_type: str
    purpose: str = "community_media"
    is_private: bool = False
    owner_id: str | None = None
    entity_type: str | None = None  # "community" or "event"
    entity_id: str | None = None
    size_bytes: int = 0
    url: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class StorageServiceProtocol(Protocol):
    """Protocol for Person 1's media/upload storage service."""

    def upload(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        *,
        purpose: str = "community_media",
        is_private: bool = False,
        owner_id: str | None = None,
        entity_type: str | None = None,
        entity_id: str | None = None,
    ) -> StorageFileDTO: ...

    def resolve_url(
        self,
        key: str | None,
        *,
        viewer_id: str | None = None,
    ) -> str | None: ...

    def resolve_public_url(self, key: str | None) -> str | None: ...

    def register_access_policy(
        self,
        purpose: str,
        policy_fn: Callable[[StorageFileDTO, str | None], bool],
    ) -> None: ...


class StubStorageService:
    """In-memory stub for Person 1's StorageService with policy resolution.

    TODO(contract: storage_service v1): Replace with Person 1 storage service.
    """

    def __init__(self) -> None:
        self._files: dict[str, StorageFileDTO] = {}
        self._policies: dict[str, Callable[[StorageFileDTO, str | None], bool]] = {}

    def upload(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        *,
        purpose: str = "community_media",
        is_private: bool = False,
        owner_id: str | None = None,
        entity_type: str | None = None,
        entity_id: str | None = None,
    ) -> StorageFileDTO:
        file_key = f"{purpose}/{uuid.uuid4().hex[:16]}_{filename}"
        public_url = f"https://cdn.wardwise.gov.np/{file_key}"
        file_dto = StorageFileDTO(
            key=file_key,
            filename=filename,
            content_type=content_type,
            purpose=purpose,
            is_private=is_private,
            owner_id=owner_id,
            entity_type=entity_type,
            entity_id=entity_id,
            size_bytes=len(file_bytes),
            url=public_url,
        )
        self._files[file_key] = file_dto
        return file_dto

    def register_access_policy(
        self,
        purpose: str,
        policy_fn: Callable[[StorageFileDTO, str | None], bool],
    ) -> None:
        self._policies[purpose] = policy_fn

    def resolve_public_url(self, key: str | None) -> str | None:
        return self.resolve_url(key)

    def resolve_url(
        self,
        key: str | None,
        *,
        viewer_id: str | None = None,
    ) -> str | None:
        if not key:
            return None
        file_dto = self._files.get(key)
        if not file_dto:
            return key

        if not file_dto.is_private:
            return file_dto.url

        policy = self._policies.get(file_dto.purpose)
        if not policy:
            return None

        if policy(file_dto, viewer_id):
            return file_dto.url
        return None


_default_storage = StubStorageService()


def get_storage_service() -> StorageServiceProtocol:
    return _default_storage


# ---------------------------------------------------------------------------
# TODO(contract: notice_read v1)
# Replace with: from app.services.notices import NoticeReadServiceProtocol, NoticeMetadataDTO
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class NoticeMetadataDTO:
    """Read-only civic notice projection expected from Person 3's Government Notices domain."""

    id: str
    reference_number: str
    title: str
    description: str
    issuing_authority: str
    department: str | None = None
    category: str = "announcement"
    priority: str = "normal"  # normal, important, urgent
    published_date: str | None = None
    expiry_date: str | None = None
    ward_number: int | None = None
    status: str = "published"  # "published", "draft", "archived"
    is_demo: bool = False
    attachments_count: int = 0


class NoticeReadServiceProtocol(Protocol):
    """Protocol for Person 3's read-only notice query contract.

    TODO(contract: notice_read v1): Replace with Person 3's NoticeReadService.
    """

    def get_notice(self, notice_id: str) -> NoticeMetadataDTO | None: ...

    def get_published_notices(
        self,
        *,
        ward_number: int | None = None,
        limit: int = 20,
    ) -> list[NoticeMetadataDTO]: ...


class StubNoticeReadService:
    """In-memory fake for Person 3's NoticeReadService until Person 3 delivers it."""

    def __init__(self) -> None:
        self._notices: dict[str, NoticeMetadataDTO] = {}

    def seed(self, notices: list[NoticeMetadataDTO]) -> None:
        for n in notices:
            self._notices[n.id] = n

    def get_notice(self, notice_id: str) -> NoticeMetadataDTO | None:
        return self._notices.get(notice_id)

    def get_published_notices(
        self,
        *,
        ward_number: int | None = None,
        limit: int = 20,
    ) -> list[NoticeMetadataDTO]:
        # Strictly never return unpublished drafts
        results = [
            n
            for n in self._notices.values()
            if n.status == "published"
            and (ward_number is None or n.ward_number == ward_number)
        ]
        return results[:limit]


_default_notice_read = StubNoticeReadService()


def get_notice_read_service() -> NoticeReadServiceProtocol:
    return _default_notice_read


# ---------------------------------------------------------------------------
# Retrieval Service Contract (Phase 9: AI Q&A Context Retrieval)
# Person 2 provides this read-only retrieval interface for Person 3's AI assistant.
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class RetrievalItemDTO:
    """Read-only context snippet returned for downstream AI Q&A synthesis."""

    id: str
    title: str
    snippet: str
    entity_type: str  # "community" | "event"
    url: str
    location_label: str | None = None
    category: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class RetrievalServiceProtocol(Protocol):
    """Protocol defining read-only AI context retrieval hooks for Person 3."""

    def search_communities(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> list[RetrievalItemDTO]: ...

    def search_events(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> list[RetrievalItemDTO]: ...

    def search_all(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit_per_domain: int = 5,
    ) -> list[RetrievalItemDTO]: ...


class StubRetrievalService:
    """In-memory fake of RetrievalService for Person 3's testing and development."""

    def __init__(self) -> None:
        self.communities: list[RetrievalItemDTO] = []
        self.events: list[RetrievalItemDTO] = []

    def seed_communities(self, items: list[RetrievalItemDTO]) -> None:
        self.communities.extend(items)

    def seed_events(self, items: list[RetrievalItemDTO]) -> None:
        self.events.extend(items)

    def search_communities(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> list[RetrievalItemDTO]:
        q = query.lower()
        res = [c for c in self.communities if q in c.title.lower() or q in c.snippet.lower()]
        return res[:limit]

    def search_events(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> list[RetrievalItemDTO]:
        q = query.lower()
        res = [e for e in self.events if q in e.title.lower() or q in e.snippet.lower()]
        return res[:limit]

    def search_all(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit_per_domain: int = 5,
    ) -> list[RetrievalItemDTO]:
        return self.search_communities(
            query, viewer=viewer, province=province, category=category, limit=limit_per_domain
        ) + self.search_events(
            query, viewer=viewer, province=province, category=category, limit=limit_per_domain
        )


