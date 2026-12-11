# Events & RSVP API Specification (Phase 5)

**Owner:** Person 2 (Communities & Engagement)  
**Status:** Implemented & Verified  
**Router Module:** `app.modules.events.api.router`  
**Base Path:** `/events` (Unregistered; ready for mounting into Person 1's central router)

---

## 1. Overview & Architecture

The Events API manages civic town halls, community cleanups, workshops, and gatherings across wards and municipalities.
It supports capacity limits, RSVP states, automatic waitlist promotion, attendance check-in, and cross-posting event announcements into community feeds via Person 1's canonical `PostService`.

### Core Architecture Principles:
- **Capacity & Automatic Waitlist:** When an event has a capacity cap, RSVPs transitions from `going` to `waitlist` once capacity is reached. When an existing attendee cancels or changes their RSVP to `not_going`, the next attendee on the waitlist is automatically promoted to `going` and emitted as `waitlist.promoted` domain event.
- **Canonical Post Delegation:** Event announcements posted to a community feed delegate to Person 1's canonical `PostService` using `source_type='event'` and `source_id=event_id`.
- **Domain Event Bus Emission:** Lifecycle state changes emit asynchronous events: `event.created`, `event.updated`, `event.cancelled`, `rsvp.changed`, `waitlist.promoted`, and `reminder.due`.
- **Visibility & IDOR Guards:** Attendee lists and check-in controls are restricted to the organizer or verified community moderators/admins unless public visibility is allowed.

---

## 2. Authentication & Headers

| Header | Type | Description |
|---|---|---|
| `X-User-Id` | `string` | Unique identifier of the authenticated user. In production, supplied via Person 1's JWT Bearer token. |
| `X-User-Name` | `string` (Optional) | Display name of the user. |
| `X-User-Ward` | `string` (Optional) | Ward locality (e.g., `Ward 4`). |
| `X-User-Role` | `string` (Optional) | Global system role (`citizen`, `official`, `admin`). |

---

## 3. Endpoints Reference

### 3.1 List / Discover Events
`GET /events`
- **Auth:** Optional (`get_optional_user`)
- **Query Params:**
  - `upcoming_only` (`bool`, default: `true`): Only return events where `ends_at >= now()`.
  - `ward_label` (`string`, optional): Filter by ward locality.
  - `province` (`string`, optional): Filter by province.
  - `category` (`string`, optional): Filter by category (`civic`, `cultural`, `workshop`, etc.).
  - `community_id` (`string`, optional): Filter events linked to a community.
  - `visibility` (`string`, optional): Filter by visibility (`public`, `community`, `restricted`).
  - `limit` (`int`, default: 20, max: 100)
  - `offset` (`int`, default: 0)
- **Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "e-101",
      "slug": "ward-clean-up-drive",
      "title": "Ward Clean-up Drive",
      "description": "Join us for our community cleanliness drive.",
      "category": "civic",
      "starts_at": "2026-10-01T09:00:00Z",
      "ends_at": "2026-10-01T12:00:00Z",
      "date_iso": "2026-10-01",
      "start_time": "09:00",
      "end_time": "12:00",
      "location": "Ward 4 Office Grounds",
      "venue": "Main Courtyard",
      "location_label": "Ward 4",
      "province": "Bagmati",
      "online_link": null,
      "organizer_user_id": "u-admin",
      "organizer_name": "Admin User",
      "community_id": "c-dhulikhel",
      "visibility": "public",
      "status": "published",
      "capacity": 50,
      "waitlist_enabled": true,
      "going_count": 32,
      "interested_count": 14,
      "waitlist_count": 0,
      "is_featured": false,
      "user_rsvp_status": "going",
      "user_waitlist_position": null
    }
  ],
  "total": 1
}
```

### 3.2 Create Event
`POST /events`
- **Auth:** Required
- **Request Body:**
```json
{
  "title": "Ward 4 Town Hall",
  "description": "Quarterly public hearing on infrastructure and waste management.",
  "starts_at": "2026-11-15T10:00:00Z",
  "ends_at": "2026-11-15T13:00:00Z",
  "location": "Ward 4 Community Hall",
  "venue": "Hall A",
  "location_label": "Ward 4",
  "province": "Bagmati",
  "capacity": 100,
  "waitlist_enabled": true,
  "visibility": "public",
  "category": "civic"
}
```
- **Response:** `201 Created` — Returns `EventResponse` and emits `event.created`.

### 3.3 Get Event Details
`GET /events/{id_or_slug}`
- **Auth:** Optional
- **Response:** `200 OK` — Returns `EventResponse` with `user_rsvp_status` populated if authenticated.

### 3.4 Update Event
`PATCH /events/{id_or_slug}`
- **Auth:** Required (Organizer, community moderator, or system admin)
- **Request Body:** Fields to update (`title`, `description`, `starts_at`, `ends_at`, `location`, `capacity`, `status`, etc.).
- **Response:** `200 OK` — Emits `event.updated`.

### 3.5 Cancel Event
`POST /events/{id_or_slug}/cancel`
- **Auth:** Required (Organizer, community moderator, or system admin)
- **Request Body:**
```json
{
  "reason": "Postponed due to severe weather"
}
```
- **Response:** `200 OK` — Sets `status="cancelled"` and emits `event.cancelled`.

### 3.6 Submit / Change RSVP
`POST /events/{id_or_slug}/rsvp`
- **Auth:** Required
- **Request Body:**
```json
{
  "status": "going"
}
```
- **Response:** `200 OK`
```json
{
  "event_id": "e-101",
  "user_id": "u-citizen-1",
  "status": "going",
  "waitlist_position": null,
  "checked_in": false,
  "message": "RSVP confirmed."
}
```
*Note:* If capacity is full and `waitlist_enabled` is true, status is assigned to `"waitlist"` with positive `waitlist_position`.

### 3.7 List Attendees
`GET /events/{id_or_slug}/attendees`
- **Auth:** Required (Organizer, community moderator, or platform admin)
- **Response:** `200 OK`
```json
[
  {
    "user_id": "u-citizen-1",
    "user_name": "Citizen One",
    "status": "going",
    "waitlist_position": null,
    "checked_in": false,
    "checked_in_at": null,
    "created_at": "2026-10-01T08:00:00Z"
  }
]
```

### 3.8 Check-in Attendee
`POST /events/{id_or_slug}/check-in`
- **Auth:** Required (Organizer, community moderator, or platform admin)
- **Request Body:**
```json
{
  "user_id": "u-citizen-1"
}
```
- **Response:** `200 OK` — Marks `checked_in=True` and records `checked_in_at` timestamp.

### 3.9 Announce Event in Feed
`POST /events/{id_or_slug}/announce-feed`
- **Auth:** Required (Organizer or community moderator)
- **Request Body:**
```json
{
  "community_id": "c-dhulikhel",
  "custom_message": "Don't forget to join us this weekend!"
}
```
- **Response:** `200 OK` — Delegates to Person 1's `PostService.create_post(source_type='event', ...)` without creating duplicate posts.

### 3.10 Send Event Reminder
`POST /events/{id_or_slug}/remind`
- **Auth:** Required (Organizer or platform admin)
- **Response:** `200 OK` — Dispatches `reminder.due` domain events to all confirmed attendees.
