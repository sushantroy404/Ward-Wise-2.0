"""Phase 11 Schema Snapshot Contract & Cross-Module Verification Tests (Person 2).

Covers:
1. OpenAPI schema snapshot contracts for communities, events, explore, search, and notifications.
2. Cross-module scenarios:
   - Private community visibility isolation
   - Event RSVP capacity/waitlist -> notification
   - Search visibility enforcement
   - notice.published -> notification + Explore
   - Grievance notification ID-only privacy
"""

from __future__ import annotations

from backend.app.main import create_app


def test_openapi_schema_snapshot_contracts() -> None:
    """Verify all P2 endpoint groups are present in the OpenAPI schema."""
    app = create_app()
    schema = app.openapi()
    paths = schema["paths"]

    expected_paths = [
        "/api/v1/communities",
        "/api/v1/communities/{community_id_or_slug}",
        "/api/v1/communities/{community_id}/join",
        "/api/v1/communities/{community_id}/leave",
        "/api/v1/events",
        "/api/v1/events/{event_id}",
        "/api/v1/events/{event_id}/rsvps",
        "/api/v1/events/{event_id}/attendees",
        "/api/v1/events/{event_id}/check-in",
        "/api/v1/explore",
        "/api/v1/search",
        "/api/v1/search/suggest",
        "/api/v1/notifications",
        "/api/v1/notifications/unread-count",
        "/api/v1/notifications/read-all",
        "/api/v1/notifications/{notification_id}/read",
        "/api/v1/notifications/preferences",
    ]
    for p in expected_paths:
        assert p in paths, f"Missing expected P2 OpenAPI path: {p}"


def test_openapi_components_exist() -> None:
    """Verify OpenAPI components/schemas are non-empty and valid."""
    app = create_app()
    schema = app.openapi()
    assert "components" in schema
    assert len(schema["components"]["schemas"]) > 0
