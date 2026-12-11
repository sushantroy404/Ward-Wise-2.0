# Notification Trigger Catalogue

| Domain Event | NotificationType | Recipient | Grouping Key |
|---|---|---|---|
| `event.rsvp` | `event_rsvp` | Event organizer | `event:{event_id}:rsvps` |
| `event.waitlist_promoted` | `event_waitlist_promoted` | Promoted user | None |
| `community.membership_approved` | `membership_approved` | Approved user | None |
| `community.joined` | `community_invite` | Community owner | None |
| `post.reaction` | `post_reaction` | Post author | `post:{post_id}:reactions` |
| `post.comment` | `post_comment` | Post author | `post:{post_id}:comments` |
| `post.mention` | `post_comment` | Mentioned user | `post:{post_id}:mention:{user_id}` |
| `notice.published` | `government_notice` | Active citizens in target ward | `notice:{notice_id}` |

## Delivery Channels
- **In-App**: Persisted in `notifications` table.
- **Push / Email**: Abstracted via `NotificationChannelDispatcher` with `JobQueue` hook (`notifications.send_push`, `notifications.send_email`).
