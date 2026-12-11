from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Protocol, runtime_checkable
from fastapi import BackgroundTasks, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.user import User, UserRole
from backend.app.schemas.common import PaginatedResponse, PaginationParams
from backend.app.schemas.post import FeedFilterParams, PostCreate, PostResponse


@runtime_checkable
class CurrentUserProtocol(Protocol):
    """Protocol for CurrentUser authentication dependency."""

    async def __call__(self, *args: Any, **kwargs: Any) -> User:
        ...


@runtime_checkable
class PermissionCheckerProtocol(Protocol):
    """Protocol for Role-Based Access Control dependency."""

    async def __call__(self, current_user: User) -> User:
        ...


@runtime_checkable
class PostServiceProtocol(Protocol):
    """Protocol defining the Canonical Post & Feed operations for all developers (P1, P2, P3)."""

    async def create_post(
        self,
        db: AsyncSession,
        source_type: Any = ...,
        source_id: Optional[str] = None,
        author: Optional[User] = None,
        payload: Optional[Any] = None,
        *,
        system: bool = False,
    ) -> Any:
        ...

    async def get_post(
        self, db: AsyncSession, post_id: str, current_user: Optional[User] = None
    ) -> Any:
        ...

    async def list_global_feed(
        self, db: AsyncSession, params: FeedFilterParams, current_user: Optional[User] = None
    ) -> Any:
        ...

    async def list_posts_by_source(
        self,
        db: AsyncSession,
        source_type: str,
        source_id: str,
        params: Optional[PaginationParams] = None,
        current_user: Optional[User] = None,
    ) -> Any:
        ...

    async def update_post(
        self, db: AsyncSession, post_id: str, post_in: Any, current_user: User
    ) -> Any:
        ...

    async def delete_post(
        self, db: AsyncSession, post_id: str, current_user: User
    ) -> None:
        ...

    async def restore_post(
        self, db: AsyncSession, post_id: str, current_user: User
    ) -> Any:
        ...

    async def react(
        self, db: AsyncSession, post_id: str, reaction_type: str, current_user: User
    ) -> Dict[str, Any]:
        ...

    async def save(
        self, db: AsyncSession, post_id: str, current_user: User
    ) -> Dict[str, Any]:
        ...


@runtime_checkable
class StorageServiceProtocol(Protocol):
    """Protocol for shared media and document file storage."""

    async def save_file(self, file: UploadFile, subfolder: Optional[str] = None) -> Dict[str, Any]:
        """Save an uploaded file and return metadata. Supports optional subfolder partitioning."""
        ...

    async def get_file_bytes(self, filename: str, subfolder: Optional[str] = None) -> bytes:
        """Read file bytes for OCR or processing pipeline."""
        ...


@runtime_checkable
class JobQueueProtocol(Protocol):
    """Protocol for asynchronous background job dispatching."""

    def enqueue(
        self,
        background_tasks: BackgroundTasks,
        func: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> None:
        ...


@runtime_checkable
class DomainEventBusProtocol(Protocol):
    """Protocol for domain event publishing and notification emission."""

    def subscribe(self, event_type: str, handler: Callable[[str, Dict[str, Any]], Any]) -> None:
        ...

    async def emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        ...
