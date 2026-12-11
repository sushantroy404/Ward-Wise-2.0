"""Tests for Explore aggregation, Unified Search, and Autocomplete Suggestions."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.services.p2_contracts import CanonicalPostDTO, StubPostService
from tests.conftest import auth_headers


def test_explore_and_search_with_suggestions(
    client: TestClient, stub_posts: StubPostService
) -> None:
    client.post(
        "/api/v1/communities",
        json={
            "name": "Pokhara Lakeside Civic",
            "description": "Ward 6 infrastructure and tourism updates.",
            "category": "civic",
            "province": "Gandaki Province",
            "location_label": "Pokhara Ward 6",
            "access_type": "public",
        },
        headers=auth_headers("u-1", "Kiran Adhikari"),
    )
    client.post(
        "/api/v1/events",
        json={
            "title": "Pokhara Road Safety Townhall",
            "description": "Public discussion on crosswalks.",
            "category": "civic",
            "date_iso": "2026-12-22",
            "start_time": "14:00",
            "end_time": "16:00",
            "venue": "Lakeside Hall",
            "location_label": "Pokhara Ward 6",
            "province": "Gandaki Province",
        },
        headers=auth_headers("u-1", "Kiran Adhikari"),
    )
    stub_posts.seed(
        [
            CanonicalPostDTO(
                id="p-101",
                author_id="u-1",
                author_name="Kiran Adhikari",
                author_avatar_url=None,
                community_id=None,
                community_name="Pokhara Lakeside Civic",
                community_slug="pokhara-lakeside-civic",
                created_at=datetime.now(timezone.utc),
                location_label="Pokhara",
                visibility="public",
                content="New solar streetlights installed near Phewa Lake.",
                category="civic-roads",
                province="Gandaki Province",
            )
        ]
    )

    explore_resp = client.get(
        "/api/v1/explore",
        params={"category": "civic-roads", "province": "Gandaki Province"},
    )
    assert explore_resp.status_code == 200
    explore_data = explore_resp.json()
    assert len(explore_data["communities"]) == 1
    assert len(explore_data["upcoming_events"]) == 1
    assert len(explore_data["posts"]) == 1
    assert len(explore_data["trending"]) == 1
    assert len(explore_data["people"]) == 1

    search_resp = client.get("/api/v1/search", params={"q": "Pokhara", "scope": "all"})
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert search_data["total_count"] == 3

    sugg_resp = client.get("/api/v1/search/suggestions", params={"q": "Pokhara"})
    assert sugg_resp.status_code == 200
    kinds = {item["kind"] for item in sugg_resp.json()}
    assert kinds == {"community", "event"}
