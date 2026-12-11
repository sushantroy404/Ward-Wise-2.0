# Phase 0 Audit Report: Person 1 (Core Backend, Architecture, Database, Migrations, Auth, Integration)

**Date:** 2026-12-11  
**Auditor:** Person 1 (Core Backend & Integration Owner)  
**Branch:** `p1/foundation-core`  
**Status:** COMPLETE & VERIFIED  

---

## 1. Git State & Working Tree Audit

- **Current Branch:** `p1/foundation-core`
- **Working Tree Status:** Clean (`nothing to commit, working tree clean`)
- **Active Worktree:** `C:/WardWise 2.0/Ward-Wise-2.0` at commit `bf4ca6c`
- **Recent Git Log (Last 10 Commits):**
  - `bf4ca6c`: `feat(backend): establish core architecture, models, migrations, auth, posts, feed, and tests`
  - `0ea0bcb`: `merge: complete WardWise frontend`
  - `689fef9`: `chore: checkpoint complete WardWise frontend`
  - `aae5142`: `feat(frontend): implement communities explore and events`
  - `d48a55d`: `Merge pull request #3 from sushantroy404/feature/frontend-civic-ai-notices`
  - `a9d515a`: `feat(frontend): add civic AI and government notices features`
  - `cd6966e`: `Merge pull request #2 from sushantroy404/feature/frontend-home-profile`
  - `7e39d21`: `feat(frontend): add notifications, route placeholders, and saved modal Escape handling`
  - `190c00d`: `Merge pull request #1 from sushantroy404/feature/frontend-home-profile`
  - `c9e1d94`: `feat(frontend): add shared foundation, home feed, profile, and saved posts`
- **Branch Isolation:** Strict isolation maintained on `p1/foundation-core`. Person 2 and Person 3 branches have not touched this branch directly.

---

## 2. Repository Layout & Architecture Mapping

- **Runtime & Language:** Python 3.12.10
- **Primary Framework:** FastAPI (v0.115.0+) with Uvicorn ASGI server
- **Application Entry Point:** `backend/app/main.py:app`
- **Dependency Manifests:** `backend/requirements.txt`, `pytest.ini`
- **Directory Layout:**
  ```text
  backend/
  ├── alembic.ini
  ├── requirements.txt
  ├── migrations/
  │   ├── env.py
  │   ├── script.py.mako
  │   └── versions/
  │       └── 66490d2866b9_initial_core_schema.py
  ├── app/
  │   ├── main.py
  │   ├── api/
  │   │   └── v1/
  │   │       ├── api.py (central router aggregation)
  │   │       └── endpoints/ (auth, users, posts, feed, comments, reactions, saved_posts, storage)
  │   ├── core/
  │   │   ├── config.py (Pydantic BaseSettings)
  │   │   ├── security.py (bcrypt + JWT)
  │   │   ├── dependencies.py (DB, get_current_user, RBAC require_role)
  │   │   ├── exceptions.py (AppException hierarchy)
  │   │   ├── storage.py (StorageService)
  │   │   ├── background.py (BackgroundJobService)
  │   │   └── utils.py (format_relative_time)
  │   ├── db/
  │   │   ├── base.py (Base, Naming Conventions)
  │   │   ├── session.py (async_engine, AsyncSessionLocal, get_db)
  │   │   └── init_db.py (seed data matching mock frontend data)
  │   ├── models/
  │   │   ├── base.py (BaseModel: UUID PK, created_at, updated_at)
  │   │   ├── user.py (User, UserRole)
  │   │   ├── post.py (Post, PostVisibility, PostScope)
  │   │   ├── comment.py (Comment: nested tree)
  │   │   ├── reaction.py (Reaction)
  │   │   ├── saved_post.py (SavedPost)
  │   │   ├── registry.py (Central registry for all models)
  │   │   └── __init__.py
  │   ├── schemas/ (common, user, post, comment, reaction, storage)
  │   └── services/ (user_service, post_service, comment_service, reaction_service, feed_service)
  └── tests/
      ├── conftest.py (async test client, isolated SQLite memory DB)
      └── test_{auth, users, posts, feed, comments, reactions, storage}.py
  ```
- **Configuration & Environment Handling:**
  - `backend/app/core/config.py`: `Settings` inherits from `pydantic_settings.BaseSettings`.
  - Reads from `.env` file with sensible defaults for local development.
  - Automatically transforms standard Postgres URLs (`postgresql://` or `postgres://`) to async driver format (`postgresql+asyncpg://`).
- **Database Engine & Session:**
  - Async SQLAlchemy 2.0 (`create_async_engine`, `async_sessionmaker`, `AsyncSession`).
  - Async generator `get_db` handles lifecycle, automatic commit on success, and rollback on exceptions.
  - SQLite default connection string: `sqlite+aiosqlite:///./wardwise.db` with `check_same_thread=False`.
- **ORM Base & Naming Conventions:**
  - `Base = DeclarativeBase` in `backend/app/db/base.py`.
  - Explicit constraint naming convention `POSTGRES_INDEXES_NAMING_CONVENTION` ensuring consistent index, PK, FK, and unique constraint names across both SQLite batch mode and PostgreSQL.
- **Model Registration:**
  - Centralized in `backend/app/models/registry.py`. Single source of truth imported by Alembic `env.py`.

---

## 3. Alembic Migrations & Schema Drift Audit

- **Configuration:** `backend/alembic.ini` and `backend/migrations/env.py`.
- **Batch Alter Support:** `render_as_batch=True` enabled in `env.py` to prevent SQLite table alter limitations.
- **Async Engine Handling:** `env.py` translates `sqlite+aiosqlite:///` or `postgresql+asyncpg://` to sync equivalents (`sqlite:///`, `postgresql://`) for the migration runner.
- **Migration Heads:**
  - Run: `alembic -c backend/alembic.ini heads`
  - Result: Exactly **1 head** (`66490d2866b9 (head)`).
- **History Linearity:**
  - Strict linear chain: `66490d2866b9 -> <base>`. No branching or diverged revision trees.
- **Model/Migration Drift Check:**
  - Run: `alembic -c backend/alembic.ini check`
  - Result: **"No new upgrade operations detected."** Complete synchronization between ORM metadata and database schema.
- **Risky Migrations Analysis:**
  - Revision `66490d2866b9`: Clean table definitions with explicit UUID primary keys, indexed foreign keys, indexed query columns (`ward_number`, `municipality`), and compound unique constraints on reactions and saved posts. No destructive raw SQL or un-indexed foreign keys found.

---

## 4. Authentication, Users & RBAC Audit

- **Authentication Protocol:** OAuth2 Bearer token authentication via JWT (`PyJWT`).
- **Endpoints:**
  - `POST /api/v1/auth/register`: Public citizen self-registration.
  - `POST /api/v1/auth/login`: Public credential authentication (email or username).
  - `GET /api/v1/auth/me`: Authenticated user profile retrieval.
  - `GET /api/v1/users/{user_id}`: Public user profile lookup.
  - `PATCH /api/v1/users/me`: Authenticated profile update.
- **Password Hashing:** `passlib.context.CryptContext` using industry-standard `bcrypt`. Plaintext passwords are never logged or stored.
- **Roles & Permissions:**
  - `UserRole`: `citizen`, `ward_official`, `municipality_admin`, `super_admin`.
  - Stored as non-native string enums for seamless SQLite/Postgres portability.
  - Protected endpoints utilize the `require_role(*allowed_roles)` dependency factory.
- **Current User Dependencies:**
  - `get_current_user`: Enforces authentication, verifies token validity and user `is_active` status; raises HTTP 401 on failure.
  - `get_current_user_optional`: Extracts user context if Authorization header is present without failing if anonymous (essential for multi-scope feed queries).

---

## 5. Feed, Posts, Comments & Engagement Audit

- **Post Schema:**
  - Identifiers: UUID v4 string PK (`id`), author UUID FK (`author_id`).
  - Person 2 Integration Slot: `community_id` column indexed and ready for FK linkage.
  - Person 3 Integration Slot: `gemini_summary` text column for AI digests.
  - Scope & Visibility: `PostVisibility` (`public`, `ward`, `community`) and `PostScope` (`national`, `local`, `ward`, `community`).
  - Media slots: Fully modeled (`media_type`, `media_url`, `media_alt`, `media_variant`, `media_category_label`, `media_headline`, `media_summary`).
  - Counters: `like_count`, `comment_count`, `share_count` maintained atomically on comment/reaction mutations.
- **Comments:**
  - Hierarchical structure: Self-referential `parent_id` foreign key enables nested replies.
  - Post comment counter automatically increments on creation and decrements on deletion.
- **Reactions & Saved Posts:**
  - Reactions: Compound unique constraints (`user_id` + `post_id` and `user_id` + `comment_id`) prevent duplicate likes; atomic toggle returns current state.
  - Saved Posts: Compound unique constraint (`user_id` + `post_id`) prevents duplicate bookmarks; atomic toggle returns current state.
- **Duplicates & Gaps:**
  - No duplicate schemas detected.
  - Schema directly satisfies frontend camelCase interface expectations (`createdAtLabel`, `locationLabel`, `likeCount`, `commentCount`, `isLiked`, `isSaved`).

---

## 6. Storage, Background Jobs, Error & API Conventions

- **Storage Service (`StorageService`):**
  - Location: `backend/uploads/` (mounted statically at `/uploads`).
  - File Validation: Capped at 10MB (`MAX_UPLOAD_SIZE_BYTES`); whitelist validated for image types (`.jpg`, `.jpeg`, `.png`, `.webp`, `.gif`) and documents (`.pdf`).
  - Unique naming: Random UUID hex + preserved extension prevents directory traversal and filename collisions.
- **Background Jobs (`BackgroundJobService`):**
  - Wrapper around FastAPI `BackgroundTasks`. Catches exceptions safely without crashing the request lifecycle and logs errors to `wardwise.background`.
  - Ready for asynchronous AI processing (Person 3) and notification dispatching (Person 2).
- **Error Conventions:**
  - Standardized `AppException` hierarchy:
    - `NotFoundException` (404)
    - `BadRequestException` (400)
    - `UnauthorizedException` (401)
    - `ForbiddenException` (403)
    - `ConflictException` (409)
  - Unified JSON response structure: `{"detail": "...", "code": "..."}`.
- **Pagination Conventions:**
  - Standard query parameters: `page` (default 1) and `page_size` (default 20, max 100).
  - Response wrapper: `PaginatedResponse[T]` containing `items`, `total`, `page`, `page_size`, `has_next`.
- **CORS & Logging:**
  - `CORSMiddleware` configured for Vite dev ports (5173) and alternate ports (3000).
  - Standard logging configured.

---

## 7. Test Suite Audit

- **Framework:** `pytest` + `pytest-asyncio` + `httpx.AsyncClient`.
- **Configuration:** `pytest.ini` (`pythonpath = .`, `asyncio_mode = auto`).
- **Database Isolation:** In-memory async SQLite engine with fresh schema generation per test function (`setup_test_db` fixture in `backend/tests/conftest.py`).
- **Execution Result:**
  ```text
  backend/tests/test_auth.py::test_health_check PASSED                     [  9%]
  backend/tests/test_auth.py::test_register_and_login_flow PASSED          [ 18%]
  backend/tests/test_auth.py::test_login_invalid_credentials PASSED        [ 27%]
  backend/tests/test_auth.py::test_auth_me_without_token PASSED            [ 36%]
  backend/tests/test_comments.py::test_comments_lifecycle PASSED           [ 45%]
  backend/tests/test_feed.py::test_feed_pagination_and_filtering PASSED    [ 54%]
  backend/tests/test_posts.py::test_create_and_read_post PASSED            [ 63%]
  backend/tests/test_posts.py::test_update_and_delete_post PASSED          [ 72%]
  backend/tests/test_reactions.py::test_reaction_and_saved_posts_flow PASSED [ 81%]
  backend/tests/test_storage.py::test_file_upload_success_and_validation PASSED [ 90%]
  backend/tests/test_users.py::test_user_profile_crud PASSED               [100%]
  ============================= 11 passed in 10.12s =============================
  ```
- **Coverage Summary:** 100% test passing rate across all foundation features.

---

## 8. Security Observations

1. **JWT Secret:** `SECRET_KEY` currently falls back to a development string. Production environments must inject `SECRET_KEY` via environment variables.
2. **Debug Flag:** `DEBUG` is set to `True` for development; must be disabled in production deployment manifests.
3. **Open Endpoints:**
   - Unauthenticated: `/health`, `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/feed` (public view), `GET /api/v1/posts/{id}`, `GET /api/v1/posts/{id}/comments`, `GET /api/v1/users/{id}`, `GET /uploads/{filename}`.
   - Protected: All data mutation endpoints (`POST /posts`, `DELETE /posts`, `POST /comments`, `POST /reactions`, `POST /storage/upload`, `PATCH /users/me`).
4. **Rate Limiting:** Not yet active. A rate limiting middleware (e.g. `slowapi`) should be introduced before public internet exposure to prevent auth brute-forcing.

---

## 9. Reusable Assets & Recommended Architecture Decisions

### Reusable Assets for Person 2 & Person 3
1. **Base Model (`backend/app/models/base.py`):**
   - Automatically injects UUID string primary keys and UTC `created_at` / `updated_at` columns.
2. **Current User Dependency (`backend/app/core/dependencies.py`):**
   - `get_current_user` and `require_role(UserRole.WARD_OFFICIAL, ...)` for access control.
3. **Storage Service (`backend/app/core/storage.py`):**
   - Person 3 can directly call `storage_service.save_file` for OCR documents or notice attachments.
4. **Background Job Dispatcher (`backend/app/core/background.py`):**
   - Person 3 can dispatch Gemini AI summary generation or OCR pipelines asynchronously.
5. **Central Registry (`backend/app/models/registry.py`):**
   - Central hook to integrate models while maintaining a single Alembic migration head.

### Architecture Decisions
1. **Single Alembic Head Invariant:**
   - Only Person 1 creates and applies Alembic migrations. Parallel developers submit model definitions in their respective files; Person 1 serializes revisions.
2. **Async-First Database Operations:**
   - All services must continue using `AsyncSession` and SQLAlchemy 2.0 2-phase select syntax (`select(Model).where(...)`).
3. **CamelCase API Schema Responses:**
   - Continue providing camelCase properties matching React frontend TypeScript definitions directly to eliminate serialization conversion bugs.

---

## 10. Shared Dependencies Other Developers Need from Person 1

| Component | Provided Asset | Usage Instructions for P2 / P3 |
|---|---|---|
| **User Identity** | `User`, `UserRole`, `get_current_user` | Import from `backend.app.core.dependencies` and `backend.app.models.user` |
| **RBAC Guard** | `require_role(*roles)` | Wrap endpoint handlers to restrict ward/admin functionality |
| **ORM Base** | `Base`, `BaseModel` | Import from `backend.app.models.base` for all new entities |
| **Model Registry** | `backend/app/models/registry.py` | Submit model class names for registration to generate migrations |
| **Central Router** | `backend/app/api/v1/api.py` | Mount points reserved for `/communities`, `/events`, `/notices`, `/ai`, `/hello-sarkar` |
| **File Storage** | `storage_service` | Import from `backend.app.core.storage` for uploads |
| **Background Tasks** | `background_jobs` | Import from `backend.app.core.background` for async execution |

---

## 11. Consolidated Audit Status

- `audits/AUDIT_P2.md`: **PENDING** (Person 2 has not yet submitted phase 0 audit)
- `audits/AUDIT_P3.md`: **PENDING** (Person 3 has not yet submitted phase 0 audit)
- `audits/AUDIT_CONSOLIDATED.md`: Will be compiled immediately once Person 2 and Person 3 complete their respective Phase 0 audits. No model or route conflicts exist within Person 1's scope.
