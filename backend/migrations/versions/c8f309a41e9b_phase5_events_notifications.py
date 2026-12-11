"""Phase 5 events notifications moderation and ai usage migration.

Revision ID: c8f309a41e9b
Revises: b7c19a82e44d
Create Date: 2026-12-12 02:10:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c8f309a41e9b"
down_revision: Union[str, None] = "b7c19a82e44d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create events table
    op.create_table(
        "events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("community_id", sa.String(length=36), nullable=True),
        sa.Column("organizer_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=False),
        sa.Column("ward_number", sa.Integer(), nullable=True),
        sa.Column("municipality", sa.String(length=100), nullable=False, server_default="Dhulikhel"),
        sa.Column("online_link", sa.String(length=500), nullable=True),
        sa.Column("cover_image_url", sa.String(length=500), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("visibility", sa.Enum("public", "community_only", "restricted", name="event_visibility", native_enum=False), nullable=False, server_default="public"),
        sa.Column("status", sa.Enum("draft", "published", "cancelled", name="event_status", native_enum=False), nullable=False, server_default="published"),
        sa.Column("going_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interested_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("waitlist_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("post_id", sa.String(length=36), nullable=True),
        sa.ForeignKeyConstraint(["community_id"], ["communities.id"], name="fk_events_community_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organizer_id"], ["users.id"], name="fk_events_organizer_id_users", ondelete="RESTRICT"),
    )
    op.create_index("ix_events_starts_at", "events", ["starts_at"])
    op.create_index("ix_events_ward_number", "events", ["ward_number"])
    op.create_index("ix_events_status", "events", ["status"])
    op.create_index("ix_events_visibility", "events", ["visibility"])
    op.create_index("ix_events_organizer_id", "events", ["organizer_id"])
    op.create_index("ix_events_community_id", "events", ["community_id"])

    # 2. Create event_rsvps table
    op.create_table(
        "event_rsvps",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.Enum("going", "interested", "not_going", "waitlist", name="rsvp_status", native_enum=False), nullable=False, server_default="going"),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], name="fk_event_rsvps_event_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_event_rsvps_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("event_id", "user_id", name="uq_event_rsvps_event_user"),
    )
    op.create_index("ix_event_rsvps_event_id", "event_rsvps", ["event_id"])
    op.create_index("ix_event_rsvps_user_id", "event_rsvps", ["user_id"])
    op.create_index("ix_event_rsvps_status", "event_rsvps", ["status"])

    # 3. Create notifications table
    op.create_table(
        "notifications",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("recipient_id", sa.String(length=36), nullable=False),
        sa.Column("type", sa.Enum(
            "community_invite",
            "membership_approved",
            "membership_rejected",
            "event_announcement",
            "event_rsvp",
            "event_cancelled",
            "event_waitlist_promoted",
            "post_reaction",
            "post_comment",
            "government_notice",
            "system_alert",
            name="notification_type",
            native_enum=False,
        ), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=True),
        sa.Column("target_type", sa.String(length=50), nullable=False),
        sa.Column("target_id", sa.String(length=36), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("group_key", sa.String(length=150), nullable=True),
        sa.ForeignKeyConstraint(["recipient_id"], ["users.id"], name="fk_notifications_recipient_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_notifications_actor_id", ondelete="SET NULL"),
    )
    op.create_index("ix_notifications_recipient_id", "notifications", ["recipient_id"])
    op.create_index("ix_notifications_type", "notifications", ["type"])
    op.create_index("ix_notifications_target_id", "notifications", ["target_id"])
    op.create_index("ix_notifications_read_at", "notifications", ["read_at"])
    op.create_index("ix_notifications_group_key", "notifications", ["group_key"])

    # 4. Create notification_preferences table
    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("push_enabled", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("event_reminders", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("community_updates", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("government_notices", sa.Boolean(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_notification_preferences_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_notification_preferences_user_id"),
    )
    op.create_index("ix_notification_preferences_user_id", "notification_preferences", ["user_id"])

    # 5. Create community_reports table
    op.create_table(
        "community_reports",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("community_id", sa.String(length=36), nullable=False),
        sa.Column("reporter_id", sa.String(length=36), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum("pending", "reviewed", "dismissed", "action_taken", name="community_report_status", native_enum=False),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("reviewed_by_id", sa.String(length=36), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["community_id"], ["communities.id"], name="fk_community_reports_community_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reporter_id"], ["users.id"], name="fk_community_reports_reporter_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"], name="fk_community_reports_reviewed_by_id", ondelete="SET NULL"),
    )
    op.create_index("ix_community_reports_community_id", "community_reports", ["community_id"])
    op.create_index("ix_community_reports_reporter_id", "community_reports", ["reporter_id"])
    op.create_index("ix_community_reports_status", "community_reports", ["status"])
    op.create_index("ix_community_reports_target", "community_reports", ["target_type", "target_id"])

    # 6. Create community_moderation_logs table
    op.create_table(
        "community_moderation_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("community_id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["community_id"], ["communities.id"], name="fk_comm_mod_logs_community_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_comm_mod_logs_actor_id", ondelete="RESTRICT"),
    )
    op.create_index("ix_comm_mod_logs_community_id", "community_moderation_logs", ["community_id"])
    op.create_index("ix_comm_mod_logs_actor_id", "community_moderation_logs", ["actor_id"])
    op.create_index("ix_comm_mod_logs_action", "community_moderation_logs", ["action"])
    op.create_index("ix_comm_mod_logs_target", "community_moderation_logs", ["target_type", "target_id"])

    # 7. Create ai_usage_records table
    op.create_table(
        "ai_usage_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("feature", sa.String(length=64), nullable=False),
        sa.Column("model", sa.String(length=64), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("latency", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="success"),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=False),
        sa.Column("metadata_hash", sa.String(length=128), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_ai_usage_records_user_id", ondelete="SET NULL"),
    )
    op.create_index("ix_ai_usage_records_user_id", "ai_usage_records", ["user_id"])
    op.create_index("ix_ai_usage_records_feature", "ai_usage_records", ["feature"])
    op.create_index("ix_ai_usage_records_model", "ai_usage_records", ["model"])
    op.create_index("ix_ai_usage_records_status", "ai_usage_records", ["status"])
    op.create_index("ix_ai_usage_records_request_id", "ai_usage_records", ["request_id"])
    op.create_index("ix_ai_usage_user_feature_created", "ai_usage_records", ["user_id", "feature", "created_at"])
    op.create_index("ix_ai_usage_feature_status_created", "ai_usage_records", ["feature", "status", "created_at"])


def downgrade() -> None:
    op.drop_table("ai_usage_records")
    op.drop_table("community_moderation_logs")
    op.drop_table("community_reports")
    op.drop_table("notification_preferences")
    op.drop_table("notifications")
    op.drop_table("event_rsvps")
    op.drop_table("events")
