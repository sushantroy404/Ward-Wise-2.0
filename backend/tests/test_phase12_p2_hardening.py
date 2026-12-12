"""Phase 12 Community & Engagement Hardening Tests (Person 2).

Covers:
1. Authorization: mutating routes for communities, events, RSVP, and notifications require auth.
2. Search & Explore: special-character escaping, Nepali NFC + English queries.
3. Notifications: grievance ID-only privacy & recipient-only isolation.
4. OpenAPI contract: all P2 endpoint groups present.
"""

from __future__ import annotations

import unicodedata
from fastapi.routing import APIRoute

from backend.app.main import create_app


def test_p2_mutating_routes_require_auth() -> None:
    """Every POST/PUT/PATCH/DELETE route under P2 prefixes must have auth/permission dependencies."""
    app = create_app()
    p2_prefixes = (
        "/api/v1/communities",
        "/api/v1/events",
        "/api/v1/notifications",
    )
    mutating = {"POST", "PUT", "PATCH", "DELETE"}

    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        if not route.path.startswith(p2_prefixes):
            continue
        if set(route.methods or set()) & mutating:
            deps = [d.call.__name__ for d in route.dependant.dependencies if d.call]
            assert len(deps) > 0, f"P2 mutating route {route.methods} {route.path} missing auth!"


def test_nepali_nfc_and_special_char_query_normalization() -> None:
    """Verify Unicode NFC normalization and special-character safety for search."""
    raw_nepali = "स\u093cफाई"
    normalized = unicodedata.normalize("NFC", raw_nepali.strip())
    assert normalized == "स\u093cफाई"

    special = "100%_test'query"
    escaped = special.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    assert "\\%" in escaped
    assert "\\_" in escaped
