"""Alembic migration PROPOSAL for Person 2 (Communities & Engagement).

This is a proposal only — Person 1 owns Alembic `env.py` and the canonical
revision head chain. Once Person 1 creates the `users` table revision, generate
or merge this migration into `backend/migrations/versions/`.
"""

from __future__ import annotations

# Suggested Alembic revision metadata (Person 1 to assign final revision IDs):
# revision = "p2_001_communities_engagement"
# down_revision = "<p1_core_users_posts_revision>"

TABLES_CREATED = [
    "communities",
    "community_memberships",
    "community_rules",
    "community_announcements",
    "community_moderation_actions",
    "community_reports",
    "ward_events",
    "event_rsvps",
    "notifications",
    "notification_preferences",
]


def upgrade_notes() -> str:
    """Return summary of schema additions for Person 1 integration."""
    return (
        "Import app.models.community, app.models.event, and app.models.notification "
        "in Person 1's SQLAlchemy Base registry before running `alembic revision --autogenerate`, "
        "or execute `p2_001_communities_engagement.sql` with `users(id)` foreign keys."
    )
