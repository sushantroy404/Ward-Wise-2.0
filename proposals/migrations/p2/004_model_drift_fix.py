"""Proposal 004: Person 2 Model Drift Fix (Communities, Events, Notifications).

Revision ID: p2_004_model_drift_fix
Revises: c8f309a41e9b
Create Date: 2026-12-12

SQLite and PostgreSQL safe migration proposal for Person 1 to serialize into backend/migrations/versions/.
Covers ONLY Person 2's tables:
- events: add category + index
- event_rsvps: add checked_in (server_default=false) + checked_in_by_id
- community_reports: data-preserving rename reviewed_by_id -> resolved_by_id, reviewed_at -> resolved_at
- community_moderation_logs: index & type alignment
- notification_preferences: unique index alignment on user_id
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "p2_004_model_drift_fix"
down_revision = "c8f309a41e9b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. events.category
    with op.batch_alter_table("events") as batch_op:
        batch_op.add_column(sa.Column("category", sa.String(length=50), nullable=True))
        batch_op.create_index("ix_events_category", ["category"], unique=False)

    # 2. event_rsvps.checked_in, checked_in_by_id
    with op.batch_alter_table("event_rsvps") as batch_op:
        batch_op.add_column(
            sa.Column("checked_in", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch_op.add_column(sa.Column("checked_in_by_id", sa.String(length=36), nullable=True))

    # 3. community_reports: data-preserving rename reviewed_* -> resolved_*
    with op.batch_alter_table("community_reports") as batch_op:
        batch_op.alter_column("reviewed_by_id", new_column_name="resolved_by_id")
        batch_op.alter_column("reviewed_at", new_column_name="resolved_at")

    # 4. community_moderation_logs: index alignment
    with op.batch_alter_table("community_moderation_logs") as batch_op:
        batch_op.create_index(
            "ix_community_moderation_logs_target_id", ["target_id"], unique=False
        )

    # 5. notification_preferences: unique index on user_id
    with op.batch_alter_table("notification_preferences") as batch_op:
        batch_op.create_index(
            "ix_notification_preferences_user_id", ["user_id"], unique=True
        )


def downgrade() -> None:
    with op.batch_alter_table("notification_preferences") as batch_op:
        batch_op.drop_index("ix_notification_preferences_user_id")

    with op.batch_alter_table("community_moderation_logs") as batch_op:
        batch_op.drop_index("ix_community_moderation_logs_target_id")

    with op.batch_alter_table("community_reports") as batch_op:
        batch_op.alter_column("resolved_at", new_column_name="reviewed_at")
        batch_op.alter_column("resolved_by_id", new_column_name="reviewed_by_id")

    with op.batch_alter_table("event_rsvps") as batch_op:
        batch_op.drop_column("checked_in_by_id")
        batch_op.drop_column("checked_in")

    with op.batch_alter_table("events") as batch_op:
        batch_op.drop_index("ix_events_category")
        batch_op.drop_column("category")
