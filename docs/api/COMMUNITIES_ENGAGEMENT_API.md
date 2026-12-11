# WardWise Backend API — Communities & Engagement (Person 2)

> **Owner:** Person 2 (Communities & Engagement)  
> **Router Modules:** `backend/app/api/v1/{communities,events,explore,search,notifications}.py`  
> **Contract Stubs:** `backend/app/services/p2_contracts.py` (`TODO(contract: ... v1)`)

All endpoints below are designed to be mounted under Person 1's `/api/v1` prefix.

---

## 1. Communities, Memberships, Feeds & Moderation (`/communities`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/communities` | Optional | List communities with `category`, `province`, `q`, `limit`, `offset` filters. |
| `POST` | `/communities` | Required | Create a community; creator becomes `admin` with `joined` status. |
| `GET` | `/communities/{slug_or_id}` | Optional | Full community detail payload (`community`, `posts`, `announcements`, `members`, `events`, `rules`). Private community posts hidden unless joined. |
| `PATCH` | `/communities/{slug_or_id}` | Admin | Update community metadata/access type. |
| `POST` | `/communities/{slug_or_id}/membership` | Required | `{ "action": "join" \| "leave" }`. Public joins immediately; private/restricted creates `request_pending` and notifies admins. |
| `GET` | `/communities/{slug_or_id}/members` | Optional | List members filtered by `status_filter` (`joined`, `request_pending`, `banned`). |
| `GET` | `/communities/{slug_or_id}/posts` | Optional | Community feed delegated to Person 1's `PostServiceProtocol`. Enforces private access. |
| `POST` | `/communities/{slug_or_id}/posts` | Joined Member | Create a community post via Person 1's `PostServiceProtocol`. Restricted communities require moderator/admin role. |
| `POST` | `/communities/{slug_or_id}/announcements` | Mod/Admin | Create announcement (optionally pinned) and notify all joined members. |
| `POST` | `/communities/{slug_or_id}/moderation/actions` | Mod/Admin | Apply moderation action (`approve_member`, `reject_member`, `ban`, `unban`, `warn`, `mute`, `promote_moderator`, `demote_member`, `pin_announcement`, `unpin_announcement`, `remove_post`) and record audit entry. |
| `GET` | `/communities/{slug_or_id}/moderation/actions` | Mod/Admin | View moderation audit log. |
| `POST` | `/communities/{slug_or_id}/reports` | Required | Submit a report on a `post`, `comment`, or `member`. |
| `GET` | `/communities/{slug_or_id}/reports` | Mod/Admin | List community reports (optional `status_filter`). |
| `PATCH` | `/communities/{slug_or_id}/reports/{report_id}` | Mod/Admin | Resolve or dismiss a report with optional `resolution_note`. |

---

## 2. Events, RSVP & Attendance (`/events`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/events` | Optional | List events with `category`, `province`, `community_id`, `featured_only`, `q`. |
| `POST` | `/events` | Required | Create an event; if `community_id` is set, notifies joined community members. |
| `GET` | `/events/{event_id_or_slug}` | Optional | Get single event with viewer's `rsvp_status` and `checked_in` flag. |
| `PUT` | `/events/{event_id_or_slug}/rsvp` | Required | `{ "status": "none" \| "interested" \| "going" }`. Updates `going_count` / `interested_count` and notifies organizer on `going`. |
| `GET` | `/events/{event_id_or_slug}/attendees` | Optional | List RSVP attendees (optional `status_filter`). |
| `POST` | `/events/{event_id_or_slug}/check-in` | Required | Check in self or (as organizer) another RSVP'd attendee. |

---

## 3. Explore (`/explore`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/explore` | Optional | Aggregated discovery payload (`trending`, `posts`, `communities`, `upcoming_events`, `people`) filtered by `category` and `province`. |

---

## 4. Unified Search & Suggestions (`/search`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/search` | Optional | Search across `scope` (`all`, `communities`, `events`, `posts`), `category`, `province`, `q`. |
| `GET` | `/search/suggestions` | Public | Fast autocomplete suggestions (`community`, `event`) for `q`. |

---

## 5. Notifications & Preferences (`/notifications`)

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/notifications` | Required | List user notifications (`filter`: `all`, `unread`, `communities`, `civic-events`), `unread_count`, and `preferences`. |
| `POST` | `/notifications/{notification_id}/read` | Required | Mark a single notification as read. |
| `POST` | `/notifications/read-all` | Required | Mark all unread notifications for the current user as read. |
| `GET` | `/notifications/preferences` | Required | Fetch per-user notification preferences. |
| `PATCH` | `/notifications/preferences` | Required | Update `pinned_announcements`, `replies_and_reactions`, or `civic_and_event_reminders`. |
