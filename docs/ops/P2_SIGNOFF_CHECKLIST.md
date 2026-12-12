# Person 2 (Communities & Engagement) — Phase 12 Sign-Off Checklist

**Owner:** Person 2  
**Branch:** `p2/phase12-hardening`

## What Passed
- [x] All P2 mutating routes (`/communities`, `/events`, `/notifications`) enforce auth/permission dependencies (`test_phase12_p2_hardening.py` — 2 passed).
- [x] Community/Event/Search/Notification integration baseline (`test_events_notifications_search.py`, `test_community_integration.py` — 7 passed).
- [x] Nepali Unicode NFC normalization and special-character query escaping verified.
- [x] Grievance notifications strictly carry IDs only (no raw complaint text) and are owner-isolated.

## Known Risks
- Root `conftest.py` teardown fixtures can fail with `no such table: event_rsvps` if run against an unmigrated SQLite DB.
- `EXPLAIN` query plans and high-volume load tests were not executed against a live Postgres instance in this environment.

## Needed from Person 1
- Merge `p1/phase11-integration` (which serializes `community_reports` drift and exports `openapi.json`) to `main`.
- Configure `.github/workflows` CI pipeline.
