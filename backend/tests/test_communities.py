"""Tests for Communities, Memberships, Moderation, Announcements, and Feeds."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def _create_community(
    client: TestClient,
    *,
    user_id: str = "u-admin",
    name: str = "Dhulikhel Ward 4",
    access_type: str = "public",
) -> dict:
    resp = client.post(
        "/api/v1/communities",
        json={
            "name": name,
            "description": "Local civic forum for Dhulikhel Ward 4 residents.",
            "category": "civic",
            "province": "Bagmati Province",
            "location_label": "Dhulikhel, Kavre",
            "access_type": access_type,
            "rules": ["Be respectful", "No spam"],
        },
        headers=auth_headers(user_id, "Aarav Sharma"),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_list_and_slug_collision(client: TestClient) -> None:
    c1 = _create_community(client, name="Patan Heritage")
    c2 = _create_community(client, name="Patan Heritage")
    assert c1["slug"] == "patan-heritage"
    assert c2["slug"] == "patan-heritage-2"
    assert c1["membership_status"] == "joined"
    assert c1["member_count"] == 1

    listed = client.get("/api/v1/communities", params={"province": "Bagmati Province"})
    assert listed.status_code == 200
    assert len(listed.json()) == 2


def test_public_join_leave_and_sole_admin_guard(client: TestClient) -> None:
    c = _create_community(client, user_id="u-admin")
    slug = c["slug"]

    # Member joins
    join_resp = client.post(
        f"/api/v1/communities/{slug}/membership",
        json={"action": "join"},
        headers=auth_headers("u-member", "Sita Gurung"),
    )
    assert join_resp.status_code == 200
    assert join_resp.json()["membership_status"] == "joined"
    assert join_resp.json()["member_count"] == 2

    # Sole admin cannot leave
    admin_leave = client.post(
        f"/api/v1/communities/{slug}/membership",
        json={"action": "leave"},
        headers=auth_headers("u-admin", "Aarav Sharma"),
    )
    assert admin_leave.status_code == 400

    # Member leaves
    leave_resp = client.post(
        f"/api/v1/communities/{slug}/membership",
        json={"action": "leave"},
        headers=auth_headers("u-member", "Sita Gurung"),
    )
    assert leave_resp.status_code == 200
    assert leave_resp.json()["membership_status"] == "not_joined"
    assert leave_resp.json()["member_count"] == 1


def test_private_community_approval_and_feed_access(client: TestClient) -> None:
    c = _create_community(client, user_id="u-admin", name="Private Ward Council", access_type="private")
    slug = c["slug"]

    # Non-member cannot read private feed
    denied = client.get(
        f"/api/v1/communities/{slug}/posts",
        headers=auth_headers("u-2", "Bikash Thapa"),
    )
    assert denied.status_code == 403

    # Join creates request_pending and notifies admin
    req_resp = client.post(
        f"/api/v1/communities/{slug}/membership",
        json={"action": "join"},
        headers=auth_headers("u-2", "Bikash Thapa"),
    )
    assert req_resp.status_code == 200
    assert req_resp.json()["membership_status"] == "request_pending"

    admin_notifs = client.get(
        "/api/v1/notifications", headers=auth_headers("u-admin", "Aarav Sharma")
    ).json()
    assert admin_notifs["unread_count"] == 1

    # Admin approves member
    approve = client.post(
        f"/api/v1/communities/{slug}/moderation/actions",
        json={"target_type": "member", "target_id": "u-2", "action": "approve_member"},
        headers=auth_headers("u-admin", "Aarav Sharma"),
    )
    assert approve.status_code == 201

    # Approved member can now post & view feed
    post_resp = client.post(
        f"/api/v1/communities/{slug}/posts",
        json={"content": "Agenda for Friday ward meeting"},
        headers=auth_headers("u-2", "Bikash Thapa"),
    )
    assert post_resp.status_code == 201
    feed_resp = client.get(
        f"/api/v1/communities/{slug}/posts",
        headers=auth_headers("u-2", "Bikash Thapa"),
    )
    assert feed_resp.status_code == 200
    assert len(feed_resp.json()) == 1
    assert feed_resp.json()[0]["content"] == "Agenda for Friday ward meeting"


def test_announcements_ban_and_reports(client: TestClient) -> None:
    c = _create_community(client, user_id="u-admin")
    slug = c["slug"]
    client.post(
        f"/api/v1/communities/{slug}/membership",
        json={"action": "join"},
        headers=auth_headers("u-2", "Sita Gurung"),
    )

    # Announcement notifies joined members
    ann = client.post(
        f"/api/v1/communities/{slug}/announcements",
        json={"title": "Water Supply Schedule", "body": "Supply at 6 AM tomorrow.", "is_pinned": True},
        headers=auth_headers("u-admin", "Aarav Sharma"),
    )
    assert ann.status_code == 201
    assert ann.json()["is_pinned"] is True

    member_notifs = client.get(
        "/api/v1/notifications", headers=auth_headers("u-2", "Sita Gurung")
    ).json()
    assert any(n["category"] == "announcement" for n in member_notifs["items"])

    # Report creation & resolution
    report = client.post(
        f"/api/v1/communities/{slug}/reports",
        json={"target_type": "post", "target_id": "post-1", "reason": "Off-topic spam"},
        headers=auth_headers("u-2", "Sita Gurung"),
    )
    assert report.status_code == 201
    report_id = report.json()["id"]

    resolved = client.patch(
        f"/api/v1/communities/{slug}/reports/{report_id}",
        json={"status": "resolved", "resolution_note": "Removed post"},
        headers=auth_headers("u-admin", "Aarav Sharma"),
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    # Ban prevents re-joining
    ban = client.post(
        f"/api/v1/communities/{slug}/moderation/actions",
        json={"target_type": "member", "target_id": "u-2", "action": "ban", "reason": "Spam"},
        headers=auth_headers("u-admin", "Aarav Sharma"),
    )
    assert ban.status_code == 201
    rejoin = client.post(
        f"/api/v1/communities/{slug}/membership",
        json={"action": "join"},
        headers=auth_headers("u-2", "Sita Gurung"),
    )
    assert rejoin.status_code == 403
