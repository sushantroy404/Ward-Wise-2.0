# Background Jobs and Media Storage Architecture (Phase 6)

**Owner:** Person 2 (Communities & Engagement)  
**Status:** Implemented & Verified  
**Contracts:** `JobQueueProtocol`, `StorageServiceProtocol`, `NotificationChannelProtocol`

---

## 1. Background Jobs & Handlers Overview

Person 2 integrates with Person 1's `JobQueue` contract (using `InlineJobQueue` fake in test and development until distributed queue lands).
All job handlers enforce strict **idempotency** via unique keys to guarantee that network redelivery or worker crashes do not generate duplicate notifications or duplicate state transitions.

```
       [Enqueued Job with Idempotency Key]
                       │
                       ▼
       ┌───────────────────────────────┐
       │   InlineJobQueue / JobQueue   │
       └───────────────┬───────────────┘
                       │
       ┌───────────────┼───────────────┬──────────────────┐
       ▼               ▼               ▼                  ▼
Event Reminder   Civic Digest     Channel Dispatch     Waitlist
  (24h / 1h)     (Batch Notif)    (Push / Email)      Promotion
```

---

## 2. Job Handlers Catalogue

### 2.1 Event Reminders (`engagement.events.remind`)
- **Trigger:** Scheduled 24 hours and 1 hour prior to `event.starts_at`.
- **Payload:** `{"event_id": "<id>", "window": "24h" | "1h"}`
- **Idempotency Key:** `remind:{event_id}:{window}`
- **Behavior:** Queries confirmed attendees (`status="going"`). Respects citizen preferences (`civic_and_event_reminders`). Creates in-app `reminder.due` notifications and enqueues external channel dispatch.

### 2.2 Civic & Community Digest (`engagement.notifications.digest`)
- **Trigger:** Daily/weekly scheduled worker or batch activity trigger.
- **Payload:** `{"recipient_id": "<user_id>", "digest_type": "daily", "items": [...]}`
- **Idempotency Key:** `digest:{recipient_id}:{digest_type}:{date}`
- **Behavior:** Bundles multiple unread or incoming updates into a single digest summary, suppressing inbox fatigue.

### 2.3 External Channel Dispatch (`engagement.notifications.channel_dispatch`)
- **Trigger:** Dispatched when a notification requires delivery over external channels (`push`, `email`).
- **Payload:** `{"notification_id": "<id>", "recipient_id": "<user_id>", "channels": ["push", "email"], "title": "...", "body": "...", "data": {...}}`
- **Idempotency Key:** `channel_dispatch:{notification_id}:{channel}`
- **Retry Semantics:** Interacts with registered `NotificationChannel` implementations (`PushNotificationChannel`, `EmailNotificationChannel`). If sending raises a network or downstream error, `JobQueue` automatically retries up to `max_retries` (default 3) before marking the job failed.

### 2.4 Waitlist Promotion Processing (`engagement.events.process_waitlist`)
- **Trigger:** Triggered when an event attendee cancels or capacity is expanded.
- **Payload:** `{"event_id": "<id>", "slots": <int>}`
- **Idempotency Key:** `waitlist_promote:{event_id}:{slot_token}`
- **Behavior:** Promotes the next waitlisted attendee(s) in FIFO order (`waitlist_position ASC`, `created_at ASC`), shifts status to `"going"`, re-indexes remaining waitlist positions, updates event counts, and dispatches `event.waitlist_promoted` notifications.

---

## 3. Media Storage & Access Policy (`community_media`)

Community banners and event cover images utilize Person 1's `StorageService` contract with `purpose="community_media"`.

### 3.1 Access Control Policy
The policy rule `community_media_access_policy(file_dto, viewer_id, session)` enforces:
1. **Public Assets (`is_private=False`):** Public community banners and public event covers are globally accessible by any citizen or anonymous visitor.
2. **Private Assets (`is_private=True`):**
   - Anonymous access is **denied** (`resolve_url` returns `None`).
   - The original uploader/owner is granted access.
   - For **Private Communities**: Access is strictly limited to verified active members, moderators, admins, or the community creator. Non-members cannot resolve or download the asset.
   - For **Private Events**: Access is restricted to the organizer or confirmed attendees.

---

## 4. Policy Registry Request (Shared-File Change Request for Person 1)

```python
# To be added to Person 1's storage policy initialization (e.g. app/services/storage.py):
from app.modules.communities.media import PURPOSE_COMMUNITY_MEDIA, community_media_access_policy

def register_p2_storage_policies(storage_service, session_factory):
    storage_service.register_access_policy(
        PURPOSE_COMMUNITY_MEDIA,
        lambda file_dto, viewer_id: community_media_access_policy(
            file_dto, viewer_id, session_factory()
        ),
    )
```
