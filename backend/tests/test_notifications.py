"""Tests for Notifications, Filtering, Read State, and Preferences."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.schemas.notification import NotificationTriggerCreate
from app.services.notifications.service import emit_notification
from app.services.p2_contracts import StubNotificationDispatcher
from tests.conftest import auth_headers


def test_notifications_read_state_filters_and_preferences(
    client: TestClient,
    db_session: Session,
    stub_dispatcher: StubNotificationDispatcher,
) -> None:
    emit_notification(
        db_session,
        NotificationTriggerCreate(
            recipient_user_id="u-1",
            category="announcement",
            actor_user_id="u-2",
            actor_name="Ward Admin",
            message_middle="pinned an announcement",
            context_label="Road Closure",
            target_to="/communities/ward-4",
        ),
        dispatcher=stub_dispatcher,
    )
    emit_notification(
        db_session,
        NotificationTriggerCreate(
            recipient_user_id="u-1",
            category="event",
            actor_user_id="u-2",
            actor_name="Ward Admin",
            message_middle="invited you to",
            context_label="Townhall",
            target_to="/events",
        ),
        dispatcher=stub_dispatcher,
    )
    assert len(stub_dispatcher.dispatched) == 2

    # Filter civic-events
    ev_only = client.get(
        "/api/v1/notifications",
        params={"filter": "civic-events"},
        headers=auth_headers("u-1", "User One"),
    ).json()
    assert len(ev_only["items"]) == 1
    assert ev_only["unread_count"] == 2

    # Mark one read
    first_id = ev_only["items"][0]["id"]
    mark_one = client.post(
        f"/api/v1/notifications/{first_id}/read",
        headers=auth_headers("u-1", "User One"),
    )
    assert mark_one.status_code == 200
    assert mark_one.json()["is_read"] is True

    # Mark all read
    mark_all = client.post(
        "/api/v1/notifications/read-all",
        headers=auth_headers("u-1", "User One"),
    )
    assert mark_all.status_code == 200
    assert mark_all.json()["updated_count"] == 1

    # Disable pinned_announcements preference and verify suppression
    pref_resp = client.patch(
        "/api/v1/notifications/preferences",
        json={"pinned_announcements": False},
        headers=auth_headers("u-1", "User One"),
    )
    assert pref_resp.status_code == 200
    assert pref_resp.json()["pinned_announcements"] is False

    suppressed = emit_notification(
        db_session,
        NotificationTriggerCreate(
            recipient_user_id="u-1",
            category="announcement",
            actor_user_id="u-2",
            message_middle="should be suppressed",
        ),
        dispatcher=stub_dispatcher,
    )
    assert suppressed is None
