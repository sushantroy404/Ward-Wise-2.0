"""Migration proposal for Events, RSVPs, Notifications, Preferences, and Search Indexes.

PROPOSED MIGRATION FOR PERSON 1 REVIEW AND SEQUENCING.
DO NOT EXECUTE DIRECTLY AS AN ALEMBIC HEAD WITHOUT SEQUENCING.

Tables Proposed:
1. events
2. event_rsvps
3. notifications
4. notification_preferences
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p2_phase3_events_notifications"
down_revision: Union[str, None] = "p2_communities_domain"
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
        sa.Column("checked_in", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("checked_in_by_id", sa.String(length=36), nullable=True),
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

    # 5. Search Indexes (PostgreSQL GIN / pg_trgm conditional proposals)
    # In PostgreSQL deployment:
    # op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
    # op.execute("CREATE INDEX IF NOT EXISTS ix_communities_name_trgm ON communities USING gin (name gin_trgm_ops);")
    # op.execute("CREATE INDEX IF NOT EXISTS ix_events_title_trgm ON events USING gin (title gin_trgm_ops);")


def downgrade() -> None:
    op.drop_table("notification_preferences")
    op.drop_table("notifications")
    op.drop_table("event_rsvps")
    op.drop_table("events")
