# Notifications API

## Endpoints
- `GET /api/v1/notifications` — Cursor-paginated list of notifications for the authenticated recipient (`unread_only`, `limit`, `cursor`).
- `GET /api/v1/notifications/unread-count` — Unread notification count.
- `POST /api/v1/notifications/{notification_id}/read` — Mark single notification as read (IDOR-protected: recipient only).
- `POST /api/v1/notifications/read-all` — Mark all notifications as read.
- `GET /api/v1/notifications/preferences` — Get notification preferences.
- `PUT /api/v1/notifications/preferences` — Update notification preferences.
