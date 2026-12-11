# Person 2 Phase 3 Migration Proposal: Events, Notifications & Search

## Overview
This proposal defines database tables and indexes for Phase 3:
1. `events`: Scheduled physical or online activities, with capacity, organizer, ward filtering, and counter caches (`going_count`, `interested_count`, `waitlist_count`).
2. `event_rsvps`: User RSVP records (`going`, `interested`, `not_going`, `waitlist`), unique constraint per user+event, and attendance check-in status.
3. `notifications`: User notification delivery records, read timestamps, and grouping key for de-duplication/bundling.
4. `notification_preferences`: Per-user notification toggle settings.
5. Search Index Strategy:
   - For PostgreSQL production deployment, specifies trigram GIN indexes (`pg_trgm`) for fuzzy search over `communities.name` and `events.title`.
   - Full-text tsvector index proposed for descriptions.

## Proposed Revision Info
- Revision ID: `p2_phase3_events_notifications`
- Down Revision: `p2_communities_domain`
