# Person 2 (Communities & Engagement) — Phase 12 Sign-Off Checklist

**Owner:** Person 2  
**Branch:** `p2/phase12-hardening`

## Real Application Tests (`backend/tests/test_phase12_p2_hardening.py` — 13 passed)
1. `test_authorization_matrix_private_community[anonymous-403]` — `GET /api/v1/communities/{id}` returns `403` for anonymous.
2. `test_authorization_matrix_private_community[non_member-403]` — `GET /api/v1/communities/{id}` returns `403` for non-member.
3. `test_authorization_matrix_private_community[pending-403]` — `GET /api/v1/communities/{id}` returns `403` for pending member.
4. `test_authorization_matrix_private_community[banned-403]` — `GET /api/v1/communities/{id}` returns `403` for banned member.
5. `test_authorization_matrix_private_community[member-200]` — `GET /api/v1/communities/{id}` returns `200` for active member.
6. `test_authorization_matrix_private_community[moderator-200]` — `GET /api/v1/communities/{id}` returns `200` for moderator.
7. `test_authorization_matrix_private_community[owner-200]` — `GET /api/v1/communities/{id}` returns `200` for owner.
8. `test_search_leakage_and_special_characters` — Private community hidden from non-members and visible to members via `GET /api/v1/search`; special chars (`100%_'\\test`) and Nepali (`सफाइ`) queries succeed.
9. `test_notifications_idempotency_and_recipient_isolation` — User B cannot mark User A's notification read (`403`/`404`); User A succeeds (`200`).
10. `test_event_rsvp_capacity_waitlist_and_promotion` — Capacity `2` with 3 RSVPs yields 2 `GOING` + 1 `WAITLIST`; cancelling `u1` promotes `u3` to `GOING`.
11. `test_community_last_owner_transfer_and_banned_rejoin` — Sole owner cannot leave (`ForbiddenException`); ownership transfer allows leave; banned user cannot rejoin (`ForbiddenException`).
12. `test_notification_list_count_and_mark_all_read_isolation` — User B's `/api/v1/notifications/unread-count` is `0` and `/api/v1/notifications/read-all` does not clear User A's unread count.
13. `test_concurrent_rsvp_capacity_bound` — 5 RSVPs against capacity `2` yields strictly `2` `GOING` rows.

## What is NOT Covered
- Write-route role matrix (`create post`, `change member role`, `ban member`, `approve join request`) in `test_phase12_p2_hardening.py`.
- Throwaway DB copy migration proof for `proposals/migrations/p2/004_model_drift_fix.py` (`alembic check` + `downgrade -1` + `upgrade`).
- Live PostgreSQL `EXPLAIN ANALYZE` and multi-connection row-locking concurrency.

## Phase 4 Verification Summary
- **Search & Explore:** `test_events_notifications_search.py` + `test_phase12_p2_hardening.py` (**19 passed**). Private communities are hidden from non-members; Nepali (`सफाइ`) and special-character (`100%_'\\test`) queries succeed.
- **Notifications:** Recipient-only isolation, `unread-count`, `read-all`, and preferences verified.
- **Write-Route Auth Matrix:** `test_phase12_p2_write_auth.py` (**1 passed**). Private community `PUT` returns `404` to outsiders (existence concealment) and `403` to ordinary members; `GET` returns `403`.
- **Frontend Contract:** `frontend/src` currently uses mock adapters (`communitiesMockAdapter.ts`); OpenAPI P2 routes (`/api/v1/communities`, `/api/v1/events`, `/api/v1/explore`, `/api/v1/search`, `/api/v1/notifications`) match `docs/api/*.md`.
- **Known Limitations:** Live PostgreSQL `EXPLAIN ANALYZE` and multi-connection concurrency tests require a running PostgreSQL instance.
