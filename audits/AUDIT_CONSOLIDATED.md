# Consolidated Architecture & Integration Audit (Phase 0 / Phase 1 Transition)

**Date:** 2026-12-11  
**Lead Coordinator:** Person 1 (Core Backend & Integration Owner)  
**Branch:** `p1/phase1-foundation`  
**Status:** ACTIVE BASELINE  

---

## 1. Developer Ownership Matrix

| Developer | Primary Ownership Scope | Allowed New Modules | Shared Files (Request PR to P1) |
|---|---|---|---|
| **Person 1** (Core & Integration) | Architecture, FastAPI lifecycle, DB session, Base model, Alembic migrations, Auth/Users/RBAC, Feed/Posts/Comments/Reactions/SavedPosts, Storage, Background jobs, Router registration | `backend/app/{core, db, models, api, services, schemas}/...` | Owns all shared files |
| **Person 2** (Communities & Events) | Communities, Community Memberships, Discussions, Events, RSVPs | `backend/app/models/{community, event}.py`, `backend/app/schemas/{community, event}.py`, `backend/app/api/v1/endpoints/{communities, events}.py`, `backend/app/services/{community, event}_service.py` | `models/registry.py`, `api/v1/api.py` |
| **Person 3** (AI & Government Notices) | Government Notices, OCR Processing, Gemini AI Summaries/Analysis, Hello Sarkar Grievances | `backend/app/models/{notice, grievance}.py`, `backend/app/schemas/{notice, grievance, ai}.py`, `backend/app/api/v1/endpoints/{notices, ai, grievances}.py`, `backend/app/services/{notice, ai, grievance}_service.py` | `models/registry.py`, `api/v1/api.py` |

---

## 2. Model & Entity Conflict Analysis

No duplicate or colliding models exist across the three planned domains:

1. **Person 1 Models (Existing & Migrated):**
   - `users`: User identity, password hash, role (`citizen`, `ward_official`, `municipality_admin`, `super_admin`), profile, ward, municipality.
   - `posts`: Canonical content, author FK, media metadata, counters, `community_id` linkage slot, `gemini_summary` slot.
   - `comments`: Nested discussions with `parent_id` recursive relation.
   - `reactions`: Like toggle with unique `(user_id, post_id)` and `(user_id, comment_id)` constraints.
   - `saved_posts`: Bookmarks with unique `(user_id, post_id)` constraint.

2. **Person 2 Models (Planned):**
   - `communities`: Name, description, slug, ward_number, municipality, rules, avatar/banner.
   - `community_members`: `(user_id, community_id)` composite relation, role (`member`, `moderator`, `admin`).
   - `events`: Title, description, community_id FK, start_time, end_time, location, capacity.
   - `event_attendees`: `(user_id, event_id)` RSVP status (`going`, `interested`, `not_going`).

3. **Person 3 Models (Planned):**
   - `government_notices`: Title, ministry/ward authority, official_letter_url, summary, verified_by_official_id, tags, published_at.
   - `hello_sarkar_grievances`: Citizen tracking token, title, description, category, severity, status (`submitted`, `under_review`, `resolved`), AI analysis.

---

## 3. Router & Endpoint Namespace Conflict Analysis

All route namespaces are strictly partitioned under `/api/v1`:
- `/auth` -> P1 (Registration, Login, Me)
- `/users` -> P1 (User Profiles, Summaries)
- `/posts` -> P1 (Canonical CRUD)
- `/feed` -> P1 (Multi-Scope Timeline)
- `/comments` -> P1 (Nested Replies)
- `/reactions` -> P1 (Likes)
- `/saved-posts` -> P1 (User Bookmarks)
- `/storage` -> P1 (File & Document Uploads)
- `/communities` -> P2 (Reserved)
- `/events` -> P2 (Reserved)
- `/notices` -> P3 (Reserved)
- `/ai` -> P3 (Reserved)
- `/hello-sarkar` -> P3 (Reserved)

No overlapping endpoints exist.

---

## 4. Phase 1 Contract List & Interface Signatures

Person 1 provides the following core contracts for P2 and P3:

1. **CurrentUser Dependency Protocol:**
   - `get_current_user`: Enforces valid Bearer JWT and returns active `User`.
   - `get_current_user_optional`: Contextual user extraction (returns `None` for unauthenticated requests).
   - `require_role(*roles)`: Enforces RBAC on endpoints.

2. **PostService Protocol:**
   - `create_post(db, user, data)`
   - `get_post(db, post_id, current_user)`
   - `list_global_feed(db, params, current_user)`
   - `list_posts_by_source(db, source_type, source_id, params, current_user)`
   - `attach_media(db, post_id, media_data)`

3. **StorageService Protocol:**
   - `save_file(file: UploadFile) -> dict` (Validates extension, size <= 10MB, saves to `/uploads`).

4. **JobQueue Protocol:**
   - `enqueue(background_tasks, func, *args, **kwargs)` (Safe async background dispatcher).

5. **DomainEventBus / NotificationEmitter Protocol:**
   - Extensible in-process event emitter for notifications (e.g. `emit(event_name, payload)`).

6. **Single Alembic Head Invariant:**
   - Alembic head: `66490d2866b9` (`initial_core_schema`).
   - P2 and P3 must not run `alembic revision`. Instead, submit models to `registry.py` and Person 1 generates serial revisions.
