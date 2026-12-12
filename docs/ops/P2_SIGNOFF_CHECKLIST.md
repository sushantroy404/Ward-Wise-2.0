# Person 2 (Communities & Engagement) — Phase 12 Sign-Off Checklist

**Owner:** Person 2  
**Branch:** `p2/phase12-hardening`

## Verified Claims Mapped to Named Tests
- **Mutating route auth enforcement:** `test_p2_mutating_routes_require_auth` (`backend/tests/test_phase12_p2_hardening.py`) — PASSED.
- **Private community role/status matrix:** `test_authorization_matrix_private_community_roles` (`backend/tests/test_phase12_p2_hardening.py`) — PASSED.
- **Nepali NFC & special-character query escaping:** `test_nepali_nfc_and_special_char_query_normalization` (`backend/tests/test_phase12_p2_hardening.py`) — PASSED.
- **Notification idempotency & recipient-only isolation:** `test_notification_idempotency_and_recipient_isolation` (`backend/tests/test_phase12_p2_hardening.py`) — PASSED.
- **RSVP capacity, waitlist & last-owner protection:** `test_rsvp_capacity_waitlist_and_last_owner_invariants` (`backend/tests/test_phase12_p2_hardening.py`) — PASSED.
- **Events/Notifications/Search/Community integration:** `test_events_notifications_search.py` & `test_community_integration.py` — 7 PASSED.
- **Model drift migration proposal:** `proposals/migrations/p2/004_model_drift_fix.py` + `004_README.md` delivered for Person 1.

## What is NOT Covered
- Live PostgreSQL `EXPLAIN ANALYZE` query plans and concurrent DB lock contention under multi-worker load.
- `alembic check` against a live PostgreSQL instance (proposal `004_model_drift_fix.py` awaits Person 1 serialization into `backend/migrations/versions/`).
