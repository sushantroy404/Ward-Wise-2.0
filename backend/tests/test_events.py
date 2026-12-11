"""Tests for Ward Events, RSVP, and Attendance Check-in."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_event_creation_rsvp_counts_and_checkin(client: TestClient) -> None:
    # Create community & join a member so community-linked event triggers notification
    comm = client.post(
        "/api/v1/communities",
        json={
            "name": "Lalitpur Eco Club",
            "description": "Cleanups and tree planting.",
            "category": "environment",
            "province": "Bagmati Province",
            "location_label": "Lalitpur",
            "access_type": "public",
        },
        headers=auth_headers("u-org", "Nisha Rai"),
    ).json()

    client.post(
        f"/api/v1/communities/{comm['slug']}/membership",
        json={"action": "join"},
        headers=auth_headers("u-att", "Ramesh KC"),
    )

    ev_resp = client.post(
        "/api/v1/events",
        json={
            "title": "Bagmati River Cleanup",
            "description": "Saturday morning community cleanup.",
            "category": "environment",
            "date_iso": "2026-12-20",
            "start_time": "07:00",
            "end_time": "10:00",
            "venue": "Kupandole Ghat",
            "location_label": "Lalitpur",
            "province": "Bagmati Province",
            "community_id": comm["id"],
            "is_featured": True,
        },
        headers=auth_headers("u-org", "Nisha Rai"),
    )
    assert ev_resp.status_code == 201, ev_resp.text
    ev = ev_resp.json()
    assert ev["community"]["slug"] == comm["slug"]

    # Member received event notification
    att_notifs = client.get(
        "/api/v1/notifications", headers=auth_headers("u-att", "Ramesh KC")
    ).json()
    assert any(n["category"] == "event" for n in att_notifs["items"])

    # RSVP transitions: none -> interested -> going -> none
    r1 = client.put(
        f"/api/v1/events/{ev['id']}/rsvp",
        json={"status": "interested"},
        headers=auth_headers("u-att", "Ramesh KC"),
    )
    assert r1.status_code == 200
    assert r1.json()["interested_count"] == 1
    assert r1.json()["going_count"] == 0

    r2 = client.put(
        f"/api/v1/events/{ev['id']}/rsvp",
        json={"status": "going"},
        headers=auth_headers("u-att", "Ramesh KC"),
    )
    assert r2.status_code == 200
    assert r2.json()["interested_count"] == 0
    assert r2.json()["going_count"] == 1

    # Attendees list & check-in
    attendees = client.get(f"/api/v1/events/{ev['id']}/attendees").json()
    assert len(attendees) == 1
    assert attendees[0]["checked_in"] is False

    # Non-organizer cannot check in someone else
    forbidden_ci = client.post(
        f"/api/v1/events/{ev['id']}/check-in",
        json={"user_id": "u-att"},
        headers=auth_headers("u-other", "Other User"),
    )
    assert forbidden_ci.status_code == 403

    # Self check-in succeeds
    ci = client.post(
        f"/api/v1/events/{ev['id']}/check-in",
        headers=auth_headers("u-att", "Ramesh KC"),
    )
    assert ci.status_code == 200
    assert ci.json()["checked_in"] is True

    # Reset RSVP to none clears counts & check-in
    r3 = client.put(
        f"/api/v1/events/{ev['id']}/rsvp",
        json={"status": "none"},
        headers=auth_headers("u-att", "Ramesh KC"),
    )
    assert r3.status_code == 200
    assert r3.json()["going_count"] == 0
    assert r3.json()["checked_in"] is False
