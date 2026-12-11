# Notifications API Specification (Phase 5)

**Owner:** Person 2 (Communities & Engagement)  
**Status:** Implemented & Verified  
**Router Module:** `app.modules.notifications.api.router`  
**Base Path:** `/notifications` (Unregistered; ready for mounting into Person 1's central router)

---

## 1. Overview & Architecture

The Notifications API manages in-app notifications for citizens and community organizers.
It handles lifecycle alerts across communities, events, civic discussions, and official government notices.

### Core Architecture Principles:
- **Strict IDOR Isolation:** Every notification query or update verifies that `notification.recipient_id == current_user.id`. A user cannot read, mark, or list notifications belonging to another user. Attempting to mark another user's notification yields `404 Not Found` or `403 Forbidden`.
- **Deduplication & Grouping:** Multiple rapid actions on the same target (e.g., repeated likes or comments within a 60-minute window) group under the same notification entity with incremented count metadata, avoiding inbox flooding.
- **Preference Suppression:** Citizens can mute specific notification channels or categories via `NotificationPreference`. When an event occurs for a disabled type, notification creation is cleanly suppressed.
- **Keyset / Cursor Pagination:** Paginated using `created_at` timestamps or ID cursors for high-throughput inboxes.
- **Asynchronous Delivery Hooks:** Currently in-app delivery; push and email channels hook behind `NotificationDispatcher` without blocking the main request thread.

---

## 2. Endpoints Reference

### 2.1 List Notifications
`GET /notifications`
- **Auth:** Required (`get_current_user`)
- **Query Params:**
  - `unread_only` (`bool`, default: `false`): Filter only unread notifications.
  - `cursor` (`string`, optional): Pagination cursor.
  - `limit` (`int`, default: 20, max: 100).
- **Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "notif-101",
      "recipient_id": "u-citizen-1",
      "type": "event.waitlist_promoted",
      "actor_id": "system",
      "target_type": "event",
      "target_id": "e-101",
      "payload": {
        "event_id": "e-101",
        "title": "Ward 4 Town Hall",
        "message": "A spot opened up! You have been promoted to attending."
      },
      "read_at": null,
      "created_at": "2026-10-01T09:30:00Z"
    }
  ],
  "unread_count": 1,
  "next_cursor": null
}
```

### 2.2 Get Unread Count
`GET /notifications/unread-count`
- **Auth:** Required (`get_current_user`)
- **Response:** `200 OK`
```json
{
  "unread_count": 1
}
```

### 2.3 Mark Single Notification Read
`PATCH /notifications/{id}/read`
- **Auth:** Required (`get_current_user`)
- **Response:** `200 OK` — Sets `read_at = now()`. Returns `404` or `403` if not owned by the caller.

### 2.4 Mark All Notifications Read
`POST /notifications/read-all`
- **Auth:** Required (`get_current_user`)
- **Response:** `200 OK`
```json
{
  "updated_count": 5,
  "message": "All notifications marked as read."
}
```

### 2.5 Get Notification Preferences
`GET /notifications/preferences`
- **Auth:** Required (`get_current_user`)
- **Response:** `200 OK`
```json
{
  "user_id": "u-citizen-1",
  "in_app_enabled": true,
  "push_enabled": false,
  "email_enabled": true,
  "disabled_types": ["post.reaction"]
}
```

### 2.6 Update Notification Preferences
`PUT /notifications/preferences`
- **Auth:** Required (`get_current_user`)
- **Request Body:**
```json
{
  "in_app_enabled": true,
  "push_enabled": true,
  "email_enabled": false,
  "disabled_types": ["post.reaction", "community.announcement"]
}
```
- **Response:** `200 OK` — Returns updated `NotificationPreferenceResponse`.

---

## 3. Frontend Contract: Notice Notification Cards

Civic notice notifications appear in the citizen's main inbox with distinctive visual cues and deep-linking targets.

### 3.1 Notice Published Notification Card Example
Dispatched when an official notice is gazetted for the citizen's ward or an authority they follow.

```json
{
  "id": "notif-civic-801",
  "recipient_id": "u-citizen-w4-1",
  "type": "civic",
  "actor_id": "auth-ward-4",
  "actor_name": "Ward 4 Administration",
  "actor_avatar_url": "https://storage.wardwise.gov.np/emblems/ward-4.png",
  "actor_label": "Ward Office",
  "target_type": "notice",
  "target_id": "notice-water-maintenance-2026",
  "message_prefix": "Official Notice:",
  "message_middle": "Ward 4 Administration issued a new civic notice: 'Ward 4 Water Pipeline Maintenance Schedule'.",
  "context_label": "Ward 4",
  "target_to": "/notices/notice-water-maintenance-2026",
  "payload": {
    "notice_id": "notice-water-maintenance-2026",
    "title": "Ward 4 Water Pipeline Maintenance Schedule",
    "reference_number": "WW-W4-2026-088",
    "ward_number": 4,
    "priority": "important",
    "category": "infrastructure",
    "expiry_date": "2026-10-15T00:00:00Z"
  },
  "is_read": false,
  "read_at": null,
  "created_at": "2026-10-01T08:30:00Z"
}
```

### 3.2 Notice Deadline Approaching Card Example
Dispatched $N$ days prior to an application cutoff, hearing, or registration deadline.

```json
{
  "id": "notif-civic-802",
  "recipient_id": "u-citizen-w4-1",
  "type": "civic",
  "actor_id": "auth-ward-4",
  "actor_name": "Ward 4 Revenue Office",
  "actor_label": "Civic Notice",
  "target_type": "notice",
  "target_id": "deadline-notice-tax-rebate-2026-2d",
  "message_prefix": "Deadline Approaching:",
  "message_middle": "Deadline approaching for notice 'Property Tax Rebate Application Cutoff': 2 day(s) remaining.",
  "target_to": "/notices/notice-tax-rebate-2026",
  "payload": {
    "notice_id": "notice-tax-rebate-2026",
    "title": "Property Tax Rebate Application Cutoff",
    "days_remaining": 2,
    "priority": "urgent",
    "expiry_date": "2026-10-04T17:00:00Z"
  },
  "is_read": false,
  "read_at": null,
  "created_at": "2026-10-02T09:00:00Z"
}
```

### 3.3 Notice Withdrawal Retraction Behavior
When an issuing authority withdraws a notice (`notice.withdrawn` domain event):
- All unread and read notifications tied to the notice (`target_type == 'notice'` and `target_id` matching the notice or deadline reminder prefix) are **immediately retracted** from all recipient inboxes.
- This prevents citizens from encountering 404 or dead-end pages when clicking past notifications.
- Re-delivery of either publish or withdraw events is completely idempotent and safe.
