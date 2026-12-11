# WardWise 2.0 Backend Architecture & Shared Standards

> **Owner:** Person 1 (Core Backend & Integration Owner)  
> **Audience:** Person 1 (Core), Person 2 (Communities/Engagement), Person 3 (AI/Government Services)

---

## 1. Stack & Runtime Conventions

- **Python Runtime:** Python 3.12+
- **Framework:** FastAPI (`^0.115` / `0.142+`)
- **Validation & Settings:** Pydantic v2 + Pydantic-Settings
- **ORM & Database:** SQLAlchemy 2.0 (async + sync compatible) with `aiosqlite` (default local dev / test) and PostgreSQL (`asyncpg`) in production
- **Migrations:** Alembic with strict linear version history (single head enforced by Person 1)
- **Authentication:** JWT (HMAC-SHA256) with passlib/bcrypt password hashing
- **Path / Package Structure:** Root package `backend.app`

---

## 2. Directory Layout

```
backend/
  app/
    api/
      v1/
        endpoints/
          auth.py          # Person 1: Auth & tokens
          users.py         # Person 1: User profiles & settings
          posts.py         # Person 1: Canonical posts
          comments.py      # Person 1: Canonical comments
          reactions.py     # Person 1: Post & comment reactions
          saved_posts.py   # Person 1: Saved posts
          feed.py          # Person 1: Global / local pulse feeds
          storage.py       # Person 1: Shared file uploads
          communities.py   # Person 2: Community endpoints (mounted via router)
          events.py        # Person 2: Event endpoints
          notices.py       # Person 3: Government notices
          ai.py            # Person 3: Gemini summarization & Hello Sarkar
        api.py             # Person 1: Central API router aggregation
    core/
      config.py            # Person 1: BaseSettings configuration
      security.py          # Person 1: Password hashing & JWT helpers
      dependencies.py      # Person 1: get_db, get_current_user, RBAC guards
      exceptions.py        # Person 1: Standard error handling
      storage.py           # Person 1: Local / cloud file storage
      background.py        # Person 1: Background jobs runner
    db/
      base.py              # Person 1: SQLAlchemy DeclarativeBase
      session.py           # Person 1: Engine and async session factory
      init_db.py           # Person 1: Seed data & initial setup
    models/
      base.py              # Person 1: Base model & TimestampMixin
      registry.py          # Person 1: Imports ALL models for Alembic discovery
      user.py              # Person 1: User, Role enum
      post.py              # Person 1: Post, PostMedia, PostVisibility
      comment.py           # Person 1: Post comments
      reaction.py          # Person 1: Post & comment likes/reactions
      saved_post.py        # Person 1: Saved bookmark entries
    schemas/
      common.py            # Person 1: Standard pagination, envelope, response schemas
      user.py              # Person 1: User schemas
      post.py              # Person 1: Post schemas
      comment.py           # Person 1: Comment schemas
      reaction.py          # Person 1: Reaction schemas
      saved_post.py        # Person 1: Saved post schemas
      storage.py           # Person 1: Storage schemas
    services/
      user_service.py      # Person 1
      post_service.py      # Person 1
      comment_service.py   # Person 1
      feed_service.py      # Person 1
      storage_service.py   # Person 1
    main.py                # Person 1: Application entrypoint
  migrations/
    alembic.ini
    env.py
    script.py.mako
    versions/
  tests/
    conftest.py
    test_auth.py
    test_posts.py
    test_feed.py
    test_comments.py
    test_reactions.py
    test_storage.py
```

---

## 3. Shared API Conventions

1. **API Prefix:** All endpoints live under `/api/v1`.
2. **Response Envelopes:**
   - Single item responses: Pydantic model directly or wrapped with metadata.
   - List/Pagination responses:
     ```json
     {
       "items": [...],
       "total": 42,
       "page": 1,
       "page_size": 20,
       "has_next": true
     }
     ```
3. **HTTP Status Codes:**
   - `200 OK`: Successful read/update.
   - `201 Created`: Successful creation.
   - `204 No Content`: Successful deletion.
   - `400 Bad Request`: Validation failure or business rule violation.
   - `401 Unauthorized`: Missing or invalid bearer token.
   - `403 Forbidden`: Insufficient role or permissions.
   - `404 Not Found`: Entity not found.
   - `409 Conflict`: Unique constraint violation (e.g., email or slug already exists).
   - `422 Unprocessable Entity`: Schema validation errors.
4. **Date Formatting:** ISO-8601 UTC strings (`2026-12-11T17:30:00Z`).
5. **IDs:** String identifiers (e.g., UUID4 strings) for portable front-end consumption matching `PostData['id']`.
