# Domain Design & Contract Proposals — Person 2 (Communities & Engagement)

> **Owner:** Person 2 (Communities & Engagement)  
> **Branch:** `p2/phase1-design`  
> **Audit Reference:** `audits/AUDIT_P2.md`  
> **Contract Status:** `docs/contracts/` not yet landed; stubs marked `TODO(contract: <name> v1)`.

---

## 1. Entities & Relationships

```mermaid
erDiagram
    Community ||--o{ CommunityMembership : has
    Community ||--o{ CommunityRule : defines
    Community ||--o{ CommunityAnnouncement : publishes
    Community ||--o{ CommunityModerationAction : logs
    Community ||--o{ CommunityReport : receives
    Community ||--o{ WardEvent : hosts
    WardEvent ||--o{ EventRSVP : tracks
```

### Core Entities
1. **`Community`**: Civic/local group (`id`, `slug`, `name`, `description`, `category`, `cover_image_url`, `location_label`, `province`, `access_type`, `member_count`, `posts_per_day`, `created_by_user_id`, `is_archived`, `created_at`, `updated_at`).
2. **`CommunityMembership`**: User membership in a community (`id`, `community_id`, `user_id`, `user_name`, `user_avatar_url`, `role`: `owner|admin|moderator|member`, `role_label`, `status`: `joined|request_pending|banned|left`, `location_label`, `joined_at`, `updated_at`). Unique on `(community_id, user_id)`.
3. **`CommunityRule`**: Ordered guidelines (`id`, `community_id`, `position`, `title`, `description`, `created_at`).
4. **`CommunityAnnouncement`**: Pinned/official notices (`id`, `community_id`, `author_user_id`, `author_name`, `author_role`, `title`, `body`, `is_pinned`, `created_at`, `updated_at`).
5. **`CommunityModerationAction`**: Immutable audit log (`id`, `community_id`, `actor_user_id`, `target_type`, `target_id`, `action`, `reason`, `created_at`).
6. **`CommunityReport`**: Member-submitted abuse/content reports (`id`, `community_id`, `reporter_user_id`, `target_type`, `target_id`, `reason`, `status`: `open|resolved|dismissed`, `resolved_by_user_id`, `resolution_note`, `created_at`, `resolved_at`).
7. **`WardEvent` (`Event`)**: Civic/community event (`id`, `slug`, `title`, `description`, `cover_image_url`, `category`, `date_iso`, `start_time`, `end_time`, `venue`, `location_label`, `province`, `organizer_user_id`, `organizer_name`, `organizer_role`, `community_id`, `capacity`, `waitlist_enabled`, `going_count`, `interested_count`, `waitlist_count`, `is_featured`, `status`: `draft|scheduled|cancelled|completed`).
8. **`EventRSVP`**: Per-user RSVP & attendance (`id`, `event_id`, `user_id`, `user_name`, `status`: `none|interested|going|waitlisted`, `waitlist_position`, `checked_in`, `checked_in_at`, `created_at`, `updated_at`). Unique on `(event_id, user_id)`.
9. **`Notification`**: User notification item (`id`, `recipient_user_id`, `category`, `actor_user_id`, `actor_name`, `actor_avatar_url`, `message_prefix`, `actor_label`, `message_middle`, `context_label`, `message_suffix`, `target_to`, `is_read`, `read_at`, `created_at`).
10. **`NotificationPreference`**: Per-user opt-in flags (`id`, `user_id`, `pinned_announcements`, `replies_and_reactions`, `civic_and_event_reminders`, `updated_at`).
11. **`SearchIndex` / Suggestion Data**: Read-optimized search projection (Postgres `pg_trgm` GIN + `tsvector` over `communities`, `ward_events`, and P1's `posts`/`users`) powering unified search and `/search/suggestions`.

---

## 2. Visibility Rules

| `access_type` | Discovery (Explore / Search) | Feed & Posts Read | Join Behavior | Posting Allowed |
|---|---|---|---|---|
| **`public`** | Visible | Anyone (anon or auth) | Immediate (`joined`) | Any `joined` member |
| **`private`** | Name/summary only (or hidden if unlisted) | `joined` members only (`403` otherwise) | Creates `request_pending` | Any `joined` member |
| **`restricted`** | Visible | Anyone (anon or auth) | Immediate (`joined`) or `request_pending` | `owner`, `admin`, `moderator` only |

---

## 3. Membership Lifecycle & Roles

### Membership State Machine
- `not_joined` --(`join` on `public`)--> `joined` (increments `member_count`)
- `not_joined` --(`join` on `private`)--> `request_pending` (notifies `owner`/`admin`)
- `request_pending` --(`approve_member`)--> `joined` (increments `member_count`, notifies requester)
- `request_pending` --(`reject_member` or `leave`)--> `left`
- `joined` --(`leave`)--> `left` (decrements `member_count`; blocked with `400` if user is sole `owner`)
- `joined` / `request_pending` --(`ban`)--> `banned` (decrements `member_count` if `joined`; blocks re-join with `403`)
- `banned` --(`unban`)--> `left`

### Roles Mapped to Person 1 Permission Contract (`TODO(contract: permissions v1)`)
| Community Role | Capabilities | P1 Permission Mapping |
|---|---|---|
| **`owner`** | Full control: transfer ownership, archive/delete community, promote/demote `admin`s, all `admin` rights | `community:owner` + `community:admin` |
| **`admin`** | Update community settings/rules, manage moderators, approve/reject/ban members, pin announcements, resolve reports | `community:manage`, `community:moderate` |
| **`moderator`** | Approve/reject requests, warn/mute/ban `member`s, remove posts via P1 `PostService`, pin announcements, resolve reports | `community:moderate` |
| **`member`** | View private feed, create posts (unless `restricted`), RSVP to events, submit reports | `community:participate` |

---

## 4. Event Lifecycle, RSVP States & Capacity / Waitlist Rules

- **Event Lifecycle:** `draft` -> `scheduled` -> `completed` | `cancelled`. Only `scheduled` events appear in Explore/public listings and accept new RSVPs. Cancelling an event notifies all `going`, `interested`, and `waitlisted` users.
- **RSVP States:** `none`, `interested`, `going`, `waitlisted`.
- **Capacity & Waitlist Rules:**
  - If `capacity` is `NULL`, unlimited `going` RSVPs are allowed.
  - If `capacity` is set and `going_count < capacity`, `going` succeeds immediately.
  - If `going_count >= capacity`:
    - When `waitlist_enabled = True`, a `going` request transitions to `waitlisted` (assigned monotonic `waitlist_position`, increments `waitlist_count`).
    - When `waitlist_enabled = False`, returns `409 Conflict` (`Event capacity reached`).
  - **Auto-Promotion:** When a `going` user changes RSVP to `none` or `interested`, `going_count` decrements and the lowest `waitlist_position` user is atomically promoted to `going` and notified (`category="event"`).
  - **Attendance Check-in:** Self check-in or organizer check-in marks `checked_in=True` and `checked_in_at` (only for `going`/`interested` RSVPs).

---

## 5. Community-Feed Approach (Canonical Post Contract)

- **Zero Duplicate Post Tables:** Person 2 **never** creates a `community_posts` or `posts` table.
- All posts live in Person 1's canonical `Post` table with:
  - `source_type = "community"`
  - `source_id = community.id`
- Community feed reads (`GET /communities/{slug}/posts`) and writes (`POST /communities/{slug}/posts`) enforce community visibility/membership rules in P2, then delegate storage/queries to Person 1's `PostService` (`TODO(contract: posts_interface v1)`).

---

## 6. Explore Ranking, Search Scope & Notifications

- **Explore Ranking Inputs:**
  - Posts: `score = (like_count + 2*comment_count + 3*share_count) / (age_hours + 2)^1.5`, boosted by matching `province`/ward.
  - Communities: `member_count` + `posts_per_day` + local `province` match.
  - Events: upcoming `date_iso` proximity + `going_count` + `is_featured`.
- **Search Scope:** `all` | `communities` | `events` | `posts` | `people`; `/search/suggestions` returns top prefix/trigram matches across `community` and `event` entities.
- **Notification Types & Triggers:**
  - `announcement`: Community announcement created/pinned -> joined members.
  - `event`: Community event created, RSVP `going` -> organizer, waitlist promotion -> attendee, event cancelled -> RSVPs.
  - `follow`: Private community join request -> admins; request approved -> requester.
  - `comment` / `reaction`: Emitted via P1 post/comment hooks.
  - `grievance`: Consumed from P3 notice-published / Hello Sarkar status events.
  - Preference gating: `pinned_announcements`, `replies_and_reactions`, `civic_and_event_reminders`.

---

## 7. Draft Pydantic Schemas & Endpoint List

### Key Draft Schemas (Pydantic v2)
- `CommunityCreate`, `CommunityUpdate`, `CommunityOut`, `CommunityDetailOut`, `MembershipUpdateRequest`, `CommunityMemberOut`, `CommunityAnnouncementCreate`, `CommunityAnnouncementOut`, `ModerationActionCreate`, `ModerationActionOut`, `CommunityReportCreate`, `CommunityReportResolve`, `CommunityReportOut`
- `WardEventCreate`, `WardEventOut`, `EventRsvpUpdate`, `EventAttendeeOut`, `EventCheckInRequest`
- `ExplorePayloadOut`, `TrendingDiscussionOut`, `ExplorePersonOut`
- `SearchResultsOut`, `SearchSuggestionOut`
- `NotificationsPayloadOut`, `NotificationItemOut`, `NotificationPreferencesOut`, `NotificationPreferencesUpdate`, `NotificationTriggerCreate`

### Endpoint List
| Method | Path | Auth | Permission | Request / Query | Response |
|---|---|---|---|---|---|
| `GET` | `/api/v1/communities` | Optional | Public | `category, province, q, limit, offset` | `list[CommunityOut]` |
| `POST` | `/api/v1/communities` | Required | `user:authenticated` | `CommunityCreate` | `CommunityOut` |
| `GET` | `/api/v1/communities/{slug_or_id}` | Optional | Public / Joined if private | — | `CommunityDetailOut` |
| `PATCH` | `/api/v1/communities/{slug_or_id}` | Required | `community:admin` | `CommunityUpdate` | `CommunityOut` |
| `POST` | `/api/v1/communities/{slug_or_id}/membership` | Required | `user:authenticated` | `MembershipUpdateRequest` | `CommunityOut` |
| `GET` | `/api/v1/communities/{slug_or_id}/members` | Optional | Public / Joined if private | `status_filter` | `list[CommunityMemberOut]` |
| `GET` | `/api/v1/communities/{slug_or_id}/posts` | Optional | Public / Joined if private | `limit, offset` | `list[CommunityPostOut]` |
| `POST` | `/api/v1/communities/{slug_or_id}/posts` | Required | `community:participate` | `CommunityPostCreate` | `CommunityPostOut` |
| `POST` | `/api/v1/communities/{slug_or_id}/announcements` | Required | `community:moderate` | `CommunityAnnouncementCreate` | `CommunityAnnouncementOut` |
| `POST` | `/api/v1/communities/{slug_or_id}/moderation/actions` | Required | `community:moderate` | `ModerationActionCreate` | `ModerationActionOut` |
| `GET` | `/api/v1/communities/{slug_or_id}/moderation/actions` | Required | `community:moderate` | — | `list[ModerationActionOut]` |
| `POST` | `/api/v1/communities/{slug_or_id}/reports` | Required | `user:authenticated` | `CommunityReportCreate` | `CommunityReportOut` |
| `GET` | `/api/v1/communities/{slug_or_id}/reports` | Required | `community:moderate` | `status_filter` | `list[CommunityReportOut]` |
| `PATCH` | `/api/v1/communities/{slug_or_id}/reports/{report_id}` | Required | `community:moderate` | `CommunityReportResolve` | `CommunityReportOut` |
| `GET` | `/api/v1/events` | Optional | Public | `category, province, community_id, featured_only, q, limit, offset` | `list[WardEventOut]` |
| `POST` | `/api/v1/events` | Required | `user:authenticated` | `WardEventCreate` | `WardEventOut` |
| `GET` | `/api/v1/events/{event_id_or_slug}` | Optional | Public | — | `WardEventOut` |
| `PUT` | `/api/v1/events/{event_id_or_slug}/rsvp` | Required | `user:authenticated` | `EventRsvpUpdate` | `WardEventOut` |
| `GET` | `/api/v1/events/{event_id_or_slug}/attendees` | Optional | Public | `status_filter` | `list[EventAttendeeOut]` |
| `POST` | `/api/v1/events/{event_id_or_slug}/check-in` | Required | Self or Organizer | `EventCheckInRequest` | `EventAttendeeOut` |
| `GET` | `/api/v1/explore` | Optional | Public | `category, province, limit` | `ExplorePayloadOut` |
| `GET` | `/api/v1/search` | Optional | Public | `q, scope, category, province, limit` | `SearchResultsOut` |
| `GET` | `/api/v1/search/suggestions` | Public | Public | `q, limit` | `list[SearchSuggestionOut]` |
| `GET` | `/api/v1/notifications` | Required | Self | `filter, limit, offset` | `NotificationsPayloadOut` |
| `POST` | `/api/v1/notifications/{notification_id}/read` | Required | Self | — | `NotificationItemOut` |
| `POST` | `/api/v1/notifications/read-all` | Required | Self | — | `{"updated_count": int}` |
| `GET` | `/api/v1/notifications/preferences` | Required | Self | — | `NotificationPreferencesOut` |
| `PATCH` | `/api/v1/notifications/preferences` | Required | Self | `NotificationPreferencesUpdate` | `NotificationPreferencesOut` |

---

## 8. Change Requests for Person 1 & Domain Events

### Change Request 1 — Person 1 Permission Contract (`TODO(contract: permissions v1)`)
Add scoped community/event permission primitives or dependency helpers:
- `community:owner`, `community:admin`, `community:moderate`, `community:participate`
- `event:organize` (or organizer ownership check)

### Change Request 2 — Person 1 `PostService` Contract (`TODO(contract: posts_interface v1)`)
Ensure canonical `Post` and `PostService` support:
- `source_type: Literal["feed", "community", "notice"]` (default `"feed"`)
- `source_id: str | None` (stores `community.id` when `source_type == "community"`)
- `list_posts_by_source(source_type, source_id, viewer_id, limit, offset)`
- `create_post(..., source_type="community", source_id=community_id)`
- `search_posts(query, category=None, province=None, source_type=None, limit=20)`
- `remove_post(post_id, moderator_id, reason)` (for community moderation actions)

### Change Request 3 — Domain Events (Emitted & Consumed)
- **P2 Emits:** `community.created`, `community.membership.changed`, `community.announcement.published`, `community.moderation.applied`, `event.created`, `event.rsvp.changed`, `event.waitlist.promoted`, `event.cancelled`, `notification.dispatched`
- **P2 Consumes:**
  - From **P1**: `post.commented`, `post.reacted`, `user.followed` -> triggers `comment` / `reaction` / `follow` notifications.
  - From **P3**: `notice.published`, `grievance.status_updated` -> triggers `announcement` / `grievance` notifications.

---

## 9. AI Q&A Context Retrieval Hooks (Phase 9)

- **Owner:** Person 2  
- **Consumer:** Person 3 (AI Assistant & Q&A RAG Pipeline)  
- **Implementation:** `backend/app/services/retrieval.py` (`RetrievalServiceProtocol`)
- **Key Invariants:**
  - Zero Gemini/LLM invocations (pure deterministic read queries over verified DB records).
  - Strict visibility isolation (private communities & events only accessible to active members/organizers/RSVP attendees or platform admins/moderators).
  - Hard bounding: maximum 20 items per domain, snippet strings truncated to $\le 300$ characters.
  - Unicode NFC query normalization with Nepali Devanagari script support.
  - Detailed architecture and integration examples in `docs/domain/retrieval.md`.

