"""Migration proposal for Communities, Community Memberships, and Community Rules.

PROPOSED MIGRATION FOR PERSON 1 REVIEW AND APPLICATION.
DO NOT EXECUTE DIRECTLY AS AN ALEMBIC HEAD WITHOUT SEQUENCING.

Tables Proposed:
1. communities
2. community_memberships
3. community_rules
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# Proposed revision info
revision: str = "p2_communities_domain"
down_revision: Union[str, None] = "e2b5887464d5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create communities table
    op.create_table(
        "communities",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.Enum("civic", "local", "education", "technology", "culture", "environment", name="community_category", native_enum=False), nullable=False, server_default="civic"),
        sa.Column("visibility", sa.Enum("public", "private", "restricted", name="community_visibility", native_enum=False), nullable=False, server_default="public"),
        sa.Column("province", sa.String(length=100), nullable=False, server_default="Bagmati Province"),
        sa.Column("location_label", sa.String(length=150), nullable=False, server_default="Dhulikhel, Ward 4"),
        sa.Column("ward_number", sa.Integer(), nullable=True),
        sa.Column("cover_image_url", sa.String(length=500), nullable=True),
        sa.Column("member_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("creator_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], name="fk_communities_creator_id_users", ondelete="RESTRICT"),
    )
    op.create_index("ix_communities_slug", "communities", ["slug"], unique=True)
    op.create_index("ix_communities_category", "communities", ["category"])
    op.create_index("ix_communities_visibility", "communities", ["visibility"])
    op.create_index("ix_communities_ward_number", "communities", ["ward_number"])
    op.create_index("ix_communities_creator_id", "communities", ["creator_id"])

    # 2. Create community_memberships table
    op.create_table(
        "community_memberships",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("community_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.Enum("owner", "admin", "moderator", "member", name="community_member_role", native_enum=False), nullable=False, server_default="member"),
        sa.Column("status", sa.Enum("pending", "active", "banned", "left", name="community_membership_status", native_enum=False), nullable=False, server_default="active"),
        sa.Column("banned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("banned_reason", sa.String(length=255), nullable=True),
        sa.Column("banned_by_id", sa.String(length=36), nullable=True),
        sa.Column("approved_by_id", sa.String(length=36), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["community_id"], ["communities.id"], name="fk_community_memberships_community_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_community_memberships_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("community_id", "user_id", name="uq_community_memberships_community_user"),
    )
    op.create_index("ix_community_memberships_community_id", "community_memberships", ["community_id"])
    op.create_index("ix_community_memberships_user_id", "community_memberships", ["user_id"])
    op.create_index("ix_community_memberships_status", "community_memberships", ["status"])

    # 3. Create community_rules table
    op.create_table(
        "community_rules",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column("community_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["community_id"], ["communities.id"], name="fk_community_rules_community_id", ondelete="CASCADE"),
    )
    op.create_index("ix_community_rules_community_id", "community_rules", ["community_id"])


def downgrade() -> None:
    op.drop_table("community_rules")
    op.drop_table("community_memberships")
    op.drop_table("communities")
