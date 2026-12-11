# Notification Triggers & Domain Events Catalogue

**Owner:** Person 2 (Communities & Engagement)  
**Status:** Canonical Reference

---

## 1. Architecture & Flow

The notifications subsystem subscribes to domain events broadcast across the `DomainEventBus`.
Whenever an event occurs in Communities, Events, Posts (P1), or Government Services / Civic Notices (P3), the registered event handler determines:
1. Target recipients (e.g. event attendees, community moderators, post author).
2. User preferences via `NotificationPreference` (suppressing disabled event types).
3. Deduplication / grouping rules (avoiding repeated alerts).
4. Persisting the resulting `Notification` record in the database.
5. Emitting to `NotificationDispatcher` for downstream push/email delivery.

```
[Domain Event (P1/P2/P3)]
         │
         ▼
[DomainEventBus.publish]
         │
         ▼
[Notification Event Handlers]
  ├── Preference Check (NotificationPreference.disabled_types)
  ├── Deduplication & Grouping Check (60m window)
  └── DB Notification Persistence
         │
         ▼
[NotificationDispatcher (In-App / Push / Email)]
```

---

## 2. Event Catalogue

| Event Topic | Emitter Domain | Payload Contents | Recipient(s) | Description |
|---|---|---|---|---|
| `community.joined` | Communities (P2) | `community_id`, `user_id`, `user_name` | Community Admins / Moderators | Dispatched when a citizen joins a public community. |
| `community.join_requested` | Communities (P2) | `community_id`, `user_id`, `user_name` | Community Admins / Moderators | Dispatched when a citizen requests access to a private community. |
| `community.join_approved` | Communities (P2) | `community_id`, `community_name`, `user_id` | Requesting Citizen | Dispatched when moderator approves join request. |
| `community.role_changed` | Communities (P2) | `community_id`, `user_id`, `new_role` | Subject Member | Dispatched when a member is promoted or demoted. |
| `community.banned` | Communities (P2) | `community_id`, `user_id`, `reason` | Banned Member | Dispatched upon moderator ban. |
| `community.announcement` | Communities (P2) | `community_id`, `title`, `content` | All Active Members | Important announcement posted by community admins. |
| `event.created` | Events (P2) | `event_id`, `title`, `community_id` | Community Members | Alert for newly scheduled event in a joined community. |
| `event.updated` | Events (P2) | `event_id`, `title`, `changes` | Confirmed Attendees | Alert when date, time, venue, or details change. |
| `event.cancelled` | Events (P2) | `event_id`, `title`, `reason` | Confirmed Attendees & Waitlist | Alert when an event is cancelled. |
| `rsvp.changed` | Events (P2) | `event_id`, `user_id`, `status` | Event Organizer | Alert when RSVP count or status shifts. |
| `waitlist.promoted` / `event.waitlist_promoted` | Events (P2) | `event_id`, `user_id`, `title` | Promoted Attendee | Alert that capacity freed up and attendee moved from waitlist to going. |
| `reminder.due` | Events (P2) | `event_id`, `title`, `starts_at` | Confirmed Attendees | Scheduled or manual reminder before event starts. |
| `post.commented` | Posts (P1) | `post_id`, `author_id`, `commenter_name`, `preview` | Post Author | Dispatched when another user comments on citizen's post. |
| `post.reaction` | Posts (P1) | `post_id`, `author_id`, `reactor_name`, `reaction_type` | Post Author | Dispatched on likes/reactions (subject to 60m grouping). |
| `notice.published` | Civic Notices (P3) | `notice_id`, `title`, `ward_number`, `authority_id`, `is_published` | Ward Residents / Authority Followers | High-priority civic notice alert. Bypasses drafts; filtered by `civic_and_event_reminders` preference. |
| `notice.deadline_approaching` | Civic Notices (P3) / Jobs | `notice_id`, `title`, `deadline`, `days_remaining` | Ward Residents / Authority Followers | Reminder dispatched N days before civic application or public hearing deadline. |
| `grievance.draft_ready` | Hello Sarkar / AI (P3) | `grievance_id`, `draft_id`, `owner_id` | Grievance Owner | Dispatched when AI/system completes a citizen's grievance draft. **IDs only; no complaint text.** |
| `grievance.exported` | Hello Sarkar (P3) | `grievance_id`, `export_id`, `owner_id`, `format` | Grievance Owner | Dispatched when grievance packet/docket is exported. **IDs only; no complaint text.** |
| `grievance.status_updated` | Civic Services (P3) | `grievance_id`, `owner_id`, `status` | Grievance Owner | Dispatched when municipality updates case status. **IDs only; no complaint text.** |

---

## 3. Idempotency & Deduplication

- **Reaction & Like Deduplication:** Grouped by `(recipient_id, target_type, target_id, type)` within a 60-minute window. Rather than creating new records, the payload's `count` is incremented.
- **Waitlist Promotion Idempotency:** Each promotion generates a unique notification tied to `(event_id, user_id)`.
- **Notice Dispatch:** `notice.published` notices are dispatched to citizens residing in the target ward and followers of the issuing authority without duplicate inbox entries. Draft notices are strictly suppressed.
- **Notice Deadline Reminder Job (`engagement.notices.deadline_reminder`):** Uses deterministic idempotency key `target_id = f"deadline-{notice_id}-{days_remaining}d"` to prevent duplicate reminder notifications across job retries or scheduled runs.
- **Grievance Idempotency:** `draft-{grievance_id}`, `export-{grievance_id}-{export_id}`, and `status-{grievance_id}-{status}` prevent duplicate notification delivery on retries while allowing successive lifecycle transitions to notify the owner.

---

## 4. Grievance Privacy & Confidentiality Invariants (Phase 10)

Civic grievances (Hello Sarkar submissions) contain confidential complaints, whistleblowing allegations, and sensitive citizen details. To prevent inadvertent data exposure:
1. **IDs and Tokens Only:** Notification payloads (`Notification.payload`) and notification bodies (`message_middle`, `message_prefix`, `message_suffix`) MUST NEVER contain grievance titles, descriptions, raw complaint text, or notes.
2. **Owner-Exclusivity:** All grievance notifications are addressed strictly and exclusively to `owner_id`. No other citizen or unauthorized observer can retrieve or view another citizen's grievance notifications.
3. **Preference Respect:** Filtered by the citizen's `civic_and_event_reminders` preference setting.

