"""Migration proposal for Community Moderation Reports and Audit Logs.

PROPOSED MIGRATION FOR PERSON 1 REVIEW AND APPLICATION.
DO NOT EXECUTE DIRECTLY AS AN ALEMBIC HEAD WITHOUT SEQUENCING.

Tables Proposed:
1. community_reports (user reports for posts/comments/members)
2. community_moderation_logs (audit log of moderator actions)
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# Proposed revision info
revision: str = "p2_community_moderation"
down_revision: Union[str, None] = "p2_communities_domain"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create community_reports table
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

    # 2. Create community_moderation_logs table
    op.create_table(
        "community_moderation_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("community_id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column(
            "action",
            sa.Enum(
                "remove_post",
                "remove_comment",
                "ban_member",
                "unban_member",
                "warn_member",
                "update_rules",
                "update_visibility",
                name="community_moderation_action_type",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_id", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["community_id"], ["communities.id"], name="fk_community_moderation_logs_community_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name="fk_community_moderation_logs_actor_id", ondelete="CASCADE"),
    )
    op.create_index("ix_community_moderation_logs_community_id", "community_moderation_logs", ["community_id"])
    op.create_index("ix_community_moderation_logs_actor_id", "community_moderation_logs", ["actor_id"])
    op.create_index("ix_community_moderation_logs_action", "community_moderation_logs", ["action"])


def downgrade() -> None:
    op.drop_table("community_moderation_logs")
    op.drop_table("community_reports")
