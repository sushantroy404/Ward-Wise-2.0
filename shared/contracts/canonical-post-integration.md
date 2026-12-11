# Canonical Post Integration Contract & PostService v1 Spec

> **Owner:** Person 1 (Core Backend & Integration Owner)  
> **Status:** FROZEN & BINDING (v1.0)  
> **Target Audience:** Person 2 (Communities/Engagement), Person 3 (AI/Notices), Frontend Developers

---

## 1. Post Model Definition

Canonical `Post` schema in database (`posts` table):
- `id`: String (UUID PK)
- `author_id`: String (Nullable FK -> `users.id`, nullable for system/official posts)
- `type`: Enum `PostType` (`text`, `media`, `notice`, `event_share`)
- `body`: Text (canonical content, with `.content` property alias for compatibility)
- `language`: String (`ne`, `en`, default: `ne`)
- `source_type`: Enum `PostSourceType` (`global`, `community`, `government_notice`, `event`)
- `source_id`: String (nullable ID of the originating source entity)
- `status`: Enum `PostStatus` (`draft`, `published`, `removed`)
- `scope`: Enum `PostScope` (`ward`, `municipality`, `city`)
- `visibility`: Enum `PostVisibility` (`public`, `ward_only`, `community_only`)
- `ward_number`: Integer (nullable)
- `location_label`: String (nullable)
- `is_pinned`: Boolean
- `media_attachments`: JSON Array (structured attachments: `url`, `type`, `size`, `caption`)
- `moderation_flags`: JSON Object (`reported`, `hidden`, `ai_flagged`, `confidence`)
- `likes_count`: Integer (denormalized counter)
- `comments_count`: Integer (denormalized counter)
- `shares_count`: Integer (denormalized counter)
- `created_at`, `updated_at`: DateTime (UTC)
- `is_deleted`: Boolean (Soft delete flag)
- `deleted_at`: DateTime (UTC, nullable)

---

## 2. Decoupled Visibility Architecture: `SourceVisibilityResolver`

To guarantee that Person 1 does not import Person 2 (`communities`) or Person 3 (`notices`) modules, all source-specific visibility rules are evaluated through the registry:

```python
from backend.app.services.visibility_resolver import visibility_resolver

# Person 2 registers community visibility without P1 knowing P2 internals:
async def community_visibility_handler(source_id: str, viewer: Optional[User]) -> bool:
    # check if community is public or viewer is a member
    ...

visibility_resolver.register("community", community_visibility_handler)

# Person 3 registers notice visibility:
async def notice_visibility_handler(source_id: str, viewer: Optional[User]) -> bool:
    # check if notice is published / viewer has access
    ...

visibility_resolver.register("government_notice", notice_visibility_handler)
```

Default rules:
- `global` source type: Always visible (`True`).
- Unregistered source type: Default visible (`True`).

---

## 3. PostService v1 API

Location: `backend/app/services/post_service.py` (`post_service` singleton)

### 3.1 `create_post`
```python
async def create_post(
    self,
    db: AsyncSession,
    source_type: Union[str, PostSourceType] = PostSourceType.GLOBAL,
    source_id: Optional[str] = None,
    author: Optional[User] = None,
    payload: Optional[Union[PostCreate, Dict[str, Any]]] = None,
    *,
    system: bool = False,
) -> Post:
```
- Creates a new post. If `system=True`, `author` can be `None`.
- Also backwards-compatible if called with legacy positional signature: `create_post(db, author, post_in)`.

### 3.2 `get_post`
```python
async def get_post(
    self,
    db: AsyncSession,
    post_id: str,
    current_user: Optional[User] = None,
    *,
    include_deleted: bool = False,
) -> Post:
```
- Retrieves post, verifies soft-delete status, and evaluates `SourceVisibilityResolver`.
- Raises `404 Not Found` if deleted or nonexistent; raises `403 Forbidden` if visibility resolver denies access.

### 3.3 `list_global_feed`
```python
async def list_global_feed(
    self,
    db: AsyncSession,
    params: FeedFilterParams,
    current_user: Optional[User] = None,
) -> Union[CursorPaginatedResponse[PostResponse], PaginatedResponse[PostResponse]]:
```
- N+1 free eager loading (`selectinload(Post.author)`).
- Cursor pagination ordered strictly by `(created_at DESC, id DESC)`.
- Base64 opaque cursor token.
- Excludes soft-deleted posts and posts where `SourceVisibilityResolver` returns `False`.

### 3.4 `list_posts_by_source`
```python
async def list_posts_by_source(
    self,
    db: AsyncSession,
    source_type: str,
    source_id: str,
    params: Optional[PaginationParams] = None,
    current_user: Optional[User] = None,
) -> PaginatedResponse[PostResponse]:
```
- Filters posts strictly by `source_type` and `source_id`.
- Validates visibility of the source container before querying.

### 3.5 `update_post`, `delete_post`, `restore_post`
- `update_post(db, post_id, post_in, current_user)`: Updates post content/metadata. Enforces author ownership or IDOR error.
- `delete_post(db, post_id, current_user)`: Sets `is_deleted = True`, `deleted_at = now()`.
- `restore_post(db, post_id, current_user)`: Reverses soft deletion.

### 3.6 `react`, `save`, `report_post`
- `react(db, post_id, reaction_type, current_user)`: Toggles compound unique reaction `(user_id, post_id, reaction_type)` and updates counter.
- `save(db, post_id, current_user)`: Toggles user bookmark on post.
- `report_post(db, post_id, reason, details, current_user)`: Records moderation flag and emits moderation event.

---

## 4. In-Memory Fake for Parallel Developers (`FakePostService`)

Location: `backend/app/services/fake_post_service.py` (`fake_post_service` singleton)

For unit tests in Person 2 or Person 3 that test community feeds or notice broadcasts without database sessions:
```python
from backend.app.services.fake_post_service import fake_post_service

# Reset state before tests
fake_post_service.reset()

# Create post
post = await fake_post_service.create_post(
    source_type="community",
    source_id=community_id,
    author=test_user,
    payload={"content": "Welcome to Ward 3 Community!", "scope": "ward"},
)
```

---

## 5. Endpoints Summary (`/api/v1`)

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/feed` | Global feed with cursor pagination |
| `POST` | `/api/v1/posts` | Create canonical post |
| `GET` | `/api/v1/posts/{post_id}` | Get post details |
| `PATCH` | `/api/v1/posts/{post_id}` | Update post |
| `DELETE`| `/api/v1/posts/{post_id}` | Soft delete post |
| `POST` | `/api/v1/posts/{post_id}/restore` | Restore soft deleted post |
| `POST` | `/api/v1/posts/{post_id}/react` | Toggle reaction |
| `POST` | `/api/v1/posts/{post_id}/save` | Toggle save bookmark |
| `POST` | `/api/v1/posts/{post_id}/report` | Report post |
| `GET` | `/api/v1/comments/post/{post_id}`| Threaded comments list |
| `POST` | `/api/v1/comments/post/{post_id}`| Create comment (max depth 5) |
| `DELETE`| `/api/v1/comments/{comment_id}` | Soft delete comment |
| `GET` | `/api/v1/saved-posts` | List user saved posts |
