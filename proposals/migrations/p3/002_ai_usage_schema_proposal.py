"""Migration proposal for AIUsageRecord (AI Usage Tracking & Limits).

PROPOSED MIGRATION FOR PERSON 1 REVIEW AND APPLICATION.
DO NOT EXECUTE DIRECTLY AS AN ALEMBIC HEAD WITHOUT SEQUENCING.

Tables Proposed:
1. ai_usage_records (telemetry, quota counters, token tracking, latency, error codes)
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# Proposed revision info
revision: str = "p3_ai_usage_tracking"
down_revision: Union[str, None] = "p3_notices_domain"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create ai_usage_records table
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
