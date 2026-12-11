"""Migration proposal for notice domain tables (Person 3).

Target tables:
1. notice_documents
2. extraction_results
3. notice_drafts
4. notice_review_decisions
5. government_notices
6. notice_publication_records
7. notice_audit_events

IMPORTANT:
This is a PROPOSAL file located in proposals/migrations/p3/ for Person 1
to review and sequence into Alembic. It does NOT register into backend/migrations.
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = "p3_notice_domain_tables"
down_revision = "e2b5887464d5"  # Head of social core
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. notice_documents
    op.create_table(
        "notice_documents",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False, index=True),
        sa.Column("uploaded_by_user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 2. extraction_results
    op.create_table(
        "extraction_results",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("document_id", sa.String(length=36), sa.ForeignKey("notice_documents.id"), nullable=False, index=True),
        sa.Column("raw_ocr_text", sa.Text(), nullable=True),
        sa.Column("extracted_fields", sa.JSON(), nullable=False),
        sa.Column("confidence_scores", sa.JSON(), nullable=False),
        sa.Column("extraction_warnings", sa.JSON(), nullable=False),
        sa.Column("ai_provider", sa.String(length=50), nullable=False),
        sa.Column("model_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 3. notice_drafts
    op.create_table(
        "notice_drafts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("extraction_id", sa.String(length=36), sa.ForeignKey("extraction_results.id"), nullable=True, index=True),
        sa.Column("title_nepali", sa.String(length=500), nullable=False),
        sa.Column("title_english", sa.String(length=500), nullable=True),
        sa.Column("category", sa.String(length=100), server_default="general", nullable=False),
        sa.Column("ward_number", sa.Integer(), nullable=True, index=True),
        sa.Column("issuer", sa.String(length=255), nullable=False),
        sa.Column("published_date_bs", sa.String(length=20), nullable=True),
        sa.Column("published_date_ad", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deadline_date_bs", sa.String(length=20), nullable=True),
        sa.Column("deadline_date_ad", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reference_number", sa.String(length=100), nullable=True),
        sa.Column("summary_nepali", sa.Text(), nullable=True),
        sa.Column("summary_english", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(length=50), server_default="normal", nullable=False),
        sa.Column("status", sa.String(length=50), server_default="drafted", nullable=False),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 4. notice_review_decisions
    op.create_table(
        "notice_review_decisions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("draft_id", sa.String(length=36), sa.ForeignKey("notice_drafts.id"), nullable=False, index=True),
        sa.Column("reviewer_user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("decision", sa.String(length=50), nullable=False),
        sa.Column("feedback_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 5. government_notices
    op.create_table(
        "government_notices",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("title_nepali", sa.String(length=500), nullable=False),
        sa.Column("title_english", sa.String(length=500), nullable=True),
        sa.Column("category", sa.String(length=100), server_default="general", nullable=False, index=True),
        sa.Column("ward_number", sa.Integer(), nullable=True, index=True),
        sa.Column("municipality", sa.String(length=100), nullable=True),
        sa.Column("issuer", sa.String(length=255), nullable=False),
        sa.Column("reference_number", sa.String(length=100), nullable=True),
        sa.Column("published_date_bs", sa.String(length=20), nullable=True),
        sa.Column("published_date_ad", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deadline_date_bs", sa.String(length=20), nullable=True),
        sa.Column("deadline_date_ad", sa.DateTime(timezone=True), nullable=True),
        sa.Column("summary_nepali", sa.Text(), nullable=True),
        sa.Column("summary_english", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(length=50), server_default="normal", nullable=False),
        sa.Column("status", sa.String(length=50), server_default="published", nullable=False, index=True),
        sa.Column("original_document_id", sa.String(length=36), sa.ForeignKey("notice_documents.id"), nullable=True),
        sa.Column("published_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("canonical_post_id", sa.String(length=36), nullable=True, index=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 6. notice_publication_records
    op.create_table(
        "notice_publication_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("notice_id", sa.String(length=36), sa.ForeignKey("government_notices.id"), nullable=False, index=True),
        sa.Column("canonical_post_id", sa.String(length=36), nullable=False),
        sa.Column("published_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("notified_ward", sa.Integer(), nullable=True),
        sa.Column("channels_dispatched", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    # 7. notice_audit_events
    op.create_table(
        "notice_audit_events",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("notice_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("actor_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("from_status", sa.String(length=50), nullable=False),
        sa.Column("to_status", sa.String(length=50), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("extra_metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("notice_audit_events")
    op.drop_table("notice_publication_records")
    op.drop_table("government_notices")
    op.drop_table("notice_review_decisions")
    op.drop_table("notice_drafts")
    op.drop_table("extraction_results")
    op.drop_table("notice_documents")
