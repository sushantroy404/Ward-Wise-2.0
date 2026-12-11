# Phase 0 — Read-Only Audit: Person 2 (Communities & Engagement)

**Date:** 2026-12-11  
**Scope:** Communities, Memberships, Community Moderation, Community Feeds, Events, RSVP/Attendance, Explore, Search/Suggestions, Notifications & Triggers, and Frontend Contracts.

---

## 1. Git State Check

- **Current branch:** `backend-02` (HEAD at `0ea0bcb merge: complete WardWise frontend`)
- **Worktrees:** Single worktree at `C:/Users/timsi/Downloads/Ward-Wise-2.0` (`0ea0bcb [backend-02]`)
- **Recent commits (`git log --oneline -5`):**
  - `0ea0bcb` merge: complete WardWise frontend
  - `689fef9` chore: checkpoint complete WardWise frontend
  - `aae5142` feat(frontend): implement communities explore and events
  - `d48a55d` Merge pull request #3 from sushantroy404/feature/frontend-civic-ai-notices
  - `a9d515a` feat(frontend): add civic AI and government notices features
- **Working tree:** Contains untracked Phase 1 P2 backend scaffolding/tests/docs (`backend/app/api/v1/*`, `backend/app/models/*`, `backend/app/schemas/*`, `backend/app/services/*`, `backend/migrations/proposals/*`, `backend/tests/*`, `docs/api/COMMUNITIES_ENGAGEMENT_API.md`); zero tracked files modified.

---

## 2. Existing Code Inventory (Frontend & Backend)

### Frontend (Committed on `0ea0bcb`)
- **Communities:**
  - Types & Adapter interface: `frontend/src/features/communities/types.ts`
  - Mock Adapter: `frontend/src/features/communities/services/communitiesMockAdapter.ts`
  - Tests: `frontend/src/test/communities.test.tsx`, `frontend/src/test/communityDetail.test.tsx`
- **Events:**
  - Types & Adapter interface: `frontend/src/features/events/types.ts`
  - Mock Adapter: `frontend/src/features/events/services/eventsMockAdapter.ts`
  - Tests: `frontend/src/test/events.test.tsx`
- **Explore:**
  - Types & Adapter interface: `frontend/src/features/explore/types.ts`
  - Mock Adapter: `frontend/src/features/explore/services/exploreMockAdapter.ts`
  - Tests: `frontend/src/test/explore.test.tsx`
- **Notifications:**
  - Types & Adapter interface: `frontend/src/features/notifications/types.ts`
  - Mock Adapter: `frontend/src/features/notifications/services/notificationsMockAdapter.ts`
  - Context & Page: `frontend/src/features/notifications/NotificationsContext.tsx`, `NotificationsPage.tsx`
  - Tests: `frontend/src/test/notifications.test.tsx`
- **Search UI:**
  - Global search input in `frontend/src/components/layout/TopNavbar.tsx` (`searchValue`, `onSearchChange`, `onSearchSubmit`).
- **Shared Frontend Contract:**
  - `docs/team/CORE_FRONTEND_CONTRACT.md` and `frontend/src/types/common.ts` (`PostData`, `UserSummary`, `CommunityShortcut`, `LocalPulseItem`).

### Backend
- **Person 1 Core / Person 3 Services:** Not yet committed in `backend/app/` (only `.gitkeep` placeholders exist on `main`/`0ea0bcb`; no `main.py`, `config.py`, `db/base.py`, `alembic.ini`, `requirements.txt`, `pyproject.toml`, or `docker-compose.yml` in repo).
- **Person 2 Untracked Working Tree:**
  - Models: `backend/app/models/{community,event,notification}.py`
  - Schemas: `backend/app/schemas/{community,event,explore,search,notification}.py`
  - Services & Contract Stubs: `backend/app/services/p2_contracts.py`, `backend/app/services/{communities,events,explore,search,notifications}/service.py`
  - Routers: `backend/app/api/v1/{communities,events,explore,search,notifications}.py`
  - Migration Proposals: `backend/migrations/proposals/p2_001_{communities_engagement.sql,alembic_proposal.py}`
  - Tests: `backend/tests/{conftest,test_communities,test_events,test_explore_search,test_notifications}.py`

---

## 3. Frontend Contracts & Expected Endpoints

The frontend currently uses isolated `*MockAdapter` implementations (no HTTP client calls yet) with explicit adapter interfaces. Backend endpoints must satisfy these exact adapter shapes and route conventions:

### Communities (`CommunitiesAdapter` in `frontend/src/features/communities/types.ts`)
- `GET /api/v1/communities` — list communities (filterable by `category`, `province`, `q`, `limit`, `offset`) -> `Community[]`
- `POST /api/v1/communities` — create community (`CreateCommunityInput`) -> `Community`
- `GET /api/v1/communities/{slug}` — `CommunityDetailPayload` (`community`, `posts`, `announcements`, `members`, `events`, `rules`)
- `GET /api/v1/communities/{slug}/posts` — `CommunityPost[]` (paginated)
- `POST /api/v1/communities/{slug}/posts` — create post in community -> `CommunityPost`
- `GET /api/v1/communities/{slug}/announcements` — `CommunityAnnouncement[]`
- `GET /api/v1/communities/{slug}/members` — `CommunityMember[]`
- `GET /api/v1/communities/{slug}/events` — `CommunityEvent[]`
- `POST /api/v1/communities/{id_or_slug}/membership` — join/leave/cancel request (`joined` | `not_joined` | `request_pending`) -> `Community`

### Events (`EventsAdapter` in `frontend/src/features/events/types.ts`)
- `GET /api/v1/events` — list events (filterable by `category`, `province`, `community_id`, `featured_only`, `q`) -> `WardEvent[]`
- `POST /api/v1/events` — create event (`CreateEventInput`) -> `WardEvent`
- `PUT /api/v1/events/{event_id}/rsvp` — update RSVP (`none` | `interested` | `going`) -> `WardEvent`
- `GET /api/v1/events/{event_id}/attendees` & `POST /api/v1/events/{event_id}/check-in` — attendance management

### Explore (`ExploreAdapter` in `frontend/src/features/explore/types.ts`)
- `GET /api/v1/explore` — query params `category` (`all` | `civic-roads` | `local-economy` | `education` | `heritage-culture` | `environment`), `province`, `limit` -> `ExplorePayload` (`trending`, `posts`, `communities`, `people`, plus upcoming events)

### Search (`TopNavbar.tsx`)
- `GET /api/v1/search` — query params `q`, `scope` (`all` | `communities` | `events` | `posts`), `category`, `province`, `limit`
- `GET /api/v1/search/suggestions` — query params `q`, `limit` -> autocomplete suggestions

### Notifications (`NotificationsAdapter` in `frontend/src/features/notifications/types.ts`)
- `GET /api/v1/notifications` — query params `filter` (`all` | `unread` | `communities` | `civic-events`), `limit`, `offset` -> `NotificationsPayload` (`items` grouped `new`/`earlier`, `unread_count`, `preferences`)
- `POST /api/v1/notifications/{id}/read` & `POST /api/v1/notifications/read-all`
- `GET /api/v1/notifications/preferences` & `PATCH /api/v1/notifications/preferences` (`pinnedAnnouncements`, `repliesAndReactions`, `civicAndEventReminders`)

**Serialization Note:** Frontend TypeScript interfaces use `camelCase` (`coverImageUrl`, `memberCount`, `membershipStatus`, `rsvpStatus`, `isRead`, `targetTo`), whereas Python/Pydantic schemas default to `snake_case`. Either Pydantic `alias_generator=to_camel` or a frontend API adapter mapper will be needed at integration time.

---

## 4. References to Users/Posts & Person 1 Dependencies

- **User references:** Frontend `PostData.author`, `CommunityMember`, `ExplorePerson`, `NotificationItem.actorName` reference `user.id`, `name`, `avatarUrl`, `profileTo`. Person 2 must NOT duplicate a `users` table or auth; `user_id` columns must reference Person 1's canonical `users.id` once landed.
- **Post references:** Community feeds (`CommunityPost`) and Explore posts (`ExplorePost`) extend `PostData` (`frontend/src/types/common.ts`). Person 2 must NOT duplicate post/comment/reaction storage; all post reads/writes/searches must go through Person 1's canonical `PostService` interface.
- **Required from Person 1:**
  - `get_current_user` / `get_optional_user` JWT auth dependencies and role/permission helpers
  - Canonical `Base` (`DeclarativeBase`) and `get_db` SQLAlchemy session dependency
  - `PostService` protocol/implementation for community feed listing, post creation, and post search
  - Shared background job / notification delivery worker (`NotificationDispatcher`)
  - Shared media/storage URL resolution (`StorageService`) for cover images and attachments
  - Central router registration in `app.api.router` / `app.main` and Alembic `env.py` revision chain

---

## 5. Search, DB Capabilities & Notification Delivery Needs

- **Database / Search Capabilities:**
  - No `docker-compose.yml`, `alembic.ini`, or Postgres extension SQL exists in the repo yet.
  - Current P2 queries use portable SQLAlchemy `ILIKE` filtering (compatible with both SQLite for unit tests and PostgreSQL in production).
  - **Recommendation for Production:** Once Person 1 provisions PostgreSQL, add GIN trigram indexes (`pg_trgm`) on `communities(name, location_label)` and `ward_events(title, venue)` and/or `tsvector` full-text search indexes in a Postgres-specific migration.
- **Notification Delivery Needs:**
  - **In-App (Owned by P2):** Persisted `notifications` table, `new`/`earlier` grouping, unread counter, category filters, and per-user preferences (`pinned_announcements`, `replies_and_reactions`, `civic_and_event_reminders`).
  - **Push / Email / Async Fan-out (Delegated to P1 infra):** Community-wide announcements and community-linked event notifications can fan out to thousands of members; these must be enqueued via Person 1's async job/notification dispatcher rather than blocking HTTP request threads.

---

## 6. Gaps, Conflicts & Naming Analysis

- **Gaps vs Required Scope:**
  - `docs/contracts/` does not exist yet in the repository; Person 1's backend core (`main.py`, `db`, `auth`, `posts`) is not yet committed.
  - Frontend `*MockAdapter`s are not yet wired to HTTP endpoints (and expect `camelCase` JSON keys).
  - Community moderation endpoints (ban, warn, mute, approve/reject pending requests, reports) are implemented on the backend P2 layer, but frontend UI currently only exposes basic community detail/join flows.
- **Duplicate / Conflicting Code:**
  - No duplicate backend code exists from P1/P3 yet. Frontend has `features/dhulikhel-community/` directory alongside `features/communities/` (check `App.tsx` at integration time to ensure no stale duplicate route).
- **Naming Conflicts:**
  - Table `ward_events` (instead of generic `events`) avoids potential collisions with analytics/audit event tables.
  - `community_announcements` and `community_reports` are scoped with `community_` prefix to avoid colliding with Person 3's `government_notices` or Person 1's global post reports.

---

## Proposed Domain Models (Names Only)

- `Community`
- `CommunityMembership`
- `CommunityRule`
- `CommunityAnnouncement`
- `CommunityModerationAction`
- `CommunityReport`
- `WardEvent`
- `EventRsvp`
- `Notification`
- `NotificationPreference`

---

## Proposed Endpoint List

- **Communities:** `GET /communities`, `POST /communities`, `GET /communities/{slug_or_id}`, `PATCH /communities/{slug_or_id}`, `POST /communities/{slug_or_id}/membership`, `GET /communities/{slug_or_id}/members`, `GET /communities/{slug_or_id}/posts`, `POST /communities/{slug_or_id}/posts`, `POST /communities/{slug_or_id}/announcements`, `POST /communities/{slug_or_id}/moderation/actions`, `GET /communities/{slug_or_id}/moderation/actions`, `POST /communities/{slug_or_id}/reports`, `GET /communities/{slug_or_id}/reports`, `PATCH /communities/{slug_or_id}/reports/{report_id}`
- **Events:** `GET /events`, `POST /events`, `GET /events/{event_id_or_slug}`, `PUT /events/{event_id_or_slug}/rsvp`, `GET /events/{event_id_or_slug}/attendees`, `POST /events/{event_id_or_slug}/check-in`
- **Explore:** `GET /explore`
- **Search:** `GET /search`, `GET /search/suggestions`
- **Notifications:** `GET /notifications`, `POST /notifications/{notification_id}/read`, `POST /notifications/read-all`, `GET /notifications/preferences`, `PATCH /notifications/preferences`

---

## Dependencies on Person 1 & Person 3

- **Person 1:** Auth (`get_current_user`, `get_optional_user`), `Base`/`get_db`, `users` table, `PostService` canonical interface, async job/notification dispatcher, storage URL resolver, central router & Alembic integration.
- **Person 3:** Emit `grievance` / `announcement` notifications via P2's `emit_notification` trigger service when government notices are published or Hello Sarkar grievance statuses change.

---

## Risks

1. **JSON Case Mismatch:** Frontend expects `camelCase`; backend schemas default to `snake_case` unless `alias_generator` or frontend DTO mappers are aligned.
2. **Synchronous Fan-out:** Large community announcements/events notifying all members synchronously in-request will degrade latency until Person 1's background job queue is wired.
3. **Contract Drift:** Without committed `docs/contracts/` from Person 1, stubbed `PostService` and `AuthenticatedUser` shapes must be verified once Person 1 lands core backend.

---

## Handoff

- **Deliverable Created:** `audits/AUDIT_P2.md` (read-only audit; no source, config, or migration files modified during Phase 0).
- **Next Action:** Align with Person 1 on `docs/contracts/` (`auth_user v1`, `db_base v1`, `posts_interface v1`, `notification_dispatcher v1`) and JSON casing (`camelCase` vs `snake_case`) before wiring central routers and Alembic revisions.
