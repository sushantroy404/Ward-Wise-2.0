# Person 1 Core Backend Contract (Phase 1 Final)

> **Owner:** Person 1 (Core Backend & Integration Owner)  
> **Status:** ACTIVE & BINDING  
> **Target Audience:** Person 2 (Communities/Engagement), Person 3 (AI/Notices), Frontend Developers

---

## 1. Concrete Python Protocol Signatures (`backend/app/core/protocols.py`)

All parallel developers must use these typed protocols or call the underlying services directly.

### 1.1 CurrentUser Dependency & RBAC Protocol

```python
from typing import Any, Protocol, runtime_checkable
from backend.app.models.user import User, UserRole

@runtime_checkable
class CurrentUserProtocol(Protocol):
    """Dependency protocol for authenticated user extraction."""
    async def __call__(self, *args: Any, **kwargs: Any) -> User: ...

@runtime_checkable
class PermissionCheckerProtocol(Protocol):
    """Dependency protocol for Role-Based Access Control enforcement."""
    async def __call__(self, current_user: User) -> User: ...
```

**Concrete Usage:**
```python
from fastapi import Depends
from backend.app.core.dependencies import get_current_user, get_current_user_optional, require_role
from backend.app.models.user import User, UserRole

# Enforce authenticated user
@router.post("/items")
async def create_item(user: User = Depends(get_current_user)): ...

# Require specific roles
@router.post("/official-action")
async def do_official_action(
    user: User = Depends(require_role(UserRole.WARD_OFFICIAL, UserRole.MUNICIPALITY_ADMIN))
): ...
```

---

### 1.2 Canonical PostService Protocol

```python
from typing import Any, Dict, Optional, Protocol, runtime_checkable
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.models.user import User
from backend.app.schemas.common import PaginatedResponse, PaginationParams
from backend.app.schemas.post import FeedFilterParams, PostCreate, PostResponse

@runtime_checkable
class PostServiceProtocol(Protocol):
    """Canonical post, feed, and media attachment operations."""

    async def create_post(
        self, db: AsyncSession, author: User, post_in: PostCreate
    ) -> PostResponse: ...

    async def get_post(
        self, db: AsyncSession, post_id: str, current_user: Optional[User] = None
    ) -> PostResponse: ...

    async def list_global_feed(
        self, db: AsyncSession, params: FeedFilterParams, current_user: Optional[User] = None
    ) -> PaginatedResponse[PostResponse]: ...

    async def list_posts_by_source(
        self,
        db: AsyncSession,
        source_type: str,
        source_id: str,
        params: PaginationParams,
        current_user: Optional[User] = None,
    ) -> PaginatedResponse[PostResponse]: ...

    async def attach_media(
        self, db: AsyncSession, post_id: str, media_data: Dict[str, Any], current_user: User
    ) -> PostResponse: ...
```

**Concrete Usage:**
```python
from backend.app.services.post_service import post_service

# Person 2 can query posts created within a community
community_posts = await post_service.list_posts_by_source(
    db=db,
    source_type="community",
    source_id=community_id,
    params=pagination,
    current_user=user,
)
```

---

### 1.3 Shared StorageService Protocol

```python
from typing import Any, Dict, Protocol, runtime_checkable
from fastapi import UploadFile

@runtime_checkable
class StorageServiceProtocol(Protocol):
    """Safe media and document storage service."""
    async def save_file(self, file: UploadFile) -> Dict[str, Any]: ...
```

**Concrete Usage:**
```python
from backend.app.core.storage import storage_service

# Person 3 uploading official notice letters or documents
upload_meta = await storage_service.save_file(uploaded_file)
# Returns: { "filename": "...", "original_name": "...", "url": "/uploads/...", "size": 1234, "content_type": "application/pdf" }
```

---

### 1.4 JobQueue (Background Jobs) Protocol

```python
from typing import Any, Callable, Protocol, runtime_checkable
from fastapi import BackgroundTasks

@runtime_checkable
class JobQueueProtocol(Protocol):
    """FastAPI BackgroundTasks job dispatcher."""
    def enqueue(
        self,
        background_tasks: BackgroundTasks,
        func: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> None: ...
```

**Concrete Usage:**
```python
from fastapi import BackgroundTasks
from backend.app.core.background import background_jobs

background_jobs.enqueue(background_tasks, generate_gemini_summary, post_id=new_post.id)
```

---

### 1.5 DomainEventBus & NotificationEmitter Protocol

```python
from typing import Any, Callable, Dict, Protocol, runtime_checkable

@runtime_checkable
class DomainEventBusProtocol(Protocol):
    """In-process asynchronous event publisher / notification emitter."""
    def subscribe(self, event_type: str, handler: Callable[[str, Dict[str, Any]], Any]) -> None: ...
    async def emit(self, event_type: str, payload: Dict[str, Any]) -> None: ...
```

**Concrete Usage:**
```python
from backend.app.core.events import event_bus

# Subscribe to notice publications
event_bus.subscribe("notice.published", send_ward_push_notification)

# Emit event when notice is verified
await event_bus.emit("notice.published", {"notice_id": notice.id, "ward_number": 3})
```

---

## 2. API Conventions & Response Envelopes

### 2.1 Success & Error Envelopes (`backend/app/schemas/common.py`)
- Standard error response:
  ```json
  {
    "detail": "Resource not found",
    "code": "NOT_FOUND",
    "request_id": "c6a1b2..."
  }
  ```
- All responses include `X-Request-ID` header.

### 2.2 Pagination Formats
- **Cursor Pagination** (`CursorPaginationParams`, `CursorPaginatedResponse`): For feeds & infinite scrolls.
- **Page/Limit Pagination** (`PaginationParams`, `PaginatedResponse`): For rosters, directory lists, and admin tables.

---

## 3. Database Baseline Strategy (Stamp vs Migrate)

- **Fresh Environment:** Run `alembic upgrade head`.
- **Existing Pre-Alembic Database:** Run `alembic stamp 66490d2866b9` to record the initial baseline without re-running create table DDL, then run `alembic upgrade head` for subsequent migrations.
