# Events API

## Endpoints
- `POST /api/v1/events` — Create event (optional `community_id`, `category`, `capacity`, `announce_to_community`).
- `GET /api/v1/events` — List/discover events. Filters: `community_id`, `ward_number`, `category`, `starts_after`, `starts_before`, `upcoming_only`.
- `GET /api/v1/events/{event_id}` — Get event details with viewer's RSVP status.
- `PUT /api/v1/events/{event_id}` — Update event (organizer or admin only). Emits `event.updated`.
- `DELETE /api/v1/events/{event_id}` — Cancel event (organizer or admin only). Emits `event.cancelled`.
- `POST /api/v1/events/{event_id}/rsvps` — RSVP (`going`, `interested`, `not_going`). Auto-waitlists if `capacity` is full; auto-promotes earliest waitlisted user when a `going` user cancels. Emits `event.rsvp` and `event.waitlist_promoted`.
- `GET /api/v1/events/{event_id}/attendees` — List attendees. Organizers/staff see all RSVPs including `waitlist` and check-in timestamps; non-organizers see `going` attendees only.
- `POST /api/v1/events/{event_id}/check-in` — Check in an attendee (organizer or staff only).
