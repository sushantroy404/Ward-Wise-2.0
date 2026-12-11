# backend/app/modules/notices/models.py
"""SQLAlchemy ORM Domain Models for Government Notices and Grievances.

IMPORTANT ARCHITECTURAL NOTICE:
These models inherit from BaseModel (backend.app.models.base) but remain
STRICTLY UNREGISTERED in backend.app.models.registry.
TODO(contract: Registry v1) - Handed off to Person 1 for migration sequencing.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel, SoftDeleteMixin


class NoticeDocument(BaseModel, SoftDeleteMixin):
    """Raw uploaded notice document file record."""
    __tablename__ = "notice_documents"

    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    uploaded_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    # Relationships
    extractions: Mapped[List["ExtractionResult"]] = relationship(
        "ExtractionResult", back_populates="document", cascade="all, delete-orphan"
    )


class ExtractionResult(BaseModel):
    """Raw and structured OCR/LLM extraction payload from a NoticeDocument."""
    __tablename__ = "extraction_results"

    document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("notice_documents.id"), nullable=False, index=True
    )
    raw_ocr_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extracted_fields: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    confidence_scores: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    extraction_warnings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ai_provider: Mapped[str] = mapped_column(String(50), default="gemini", nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), default="gemini-2.5-flash", nullable=False)

    # Relationships
    document: Mapped["NoticeDocument"] = relationship("NoticeDocument", back_populates="extractions")
    drafts: Mapped[List["NoticeDraft"]] = relationship("NoticeDraft", back_populates="extraction")


class NoticeDraft(BaseModel):
    """Editable notice draft staging area before official approval."""
    __tablename__ = "notice_drafts"

    extraction_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("extraction_results.id"), nullable=True, index=True
    )
    title_nepali: Mapped[str] = mapped_column(String(500), nullable=False)
    title_english: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    category: Mapped[str] = mapped_column(String(100), default="general", nullable=False)
    ward_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    issuer: Mapped[str] = mapped_column(String(255), nullable=False)
    published_date_bs: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    published_date_ad: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    summary_nepali: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary_english: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(50), default="normal", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="drafted", nullable=False)  # drafted, in_review, approved, rejected
    created_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    # Relationships
    extraction: Mapped[Optional["ExtractionResult"]] = relationship("ExtractionResult", back_populates="drafts")
    reviews: Mapped[List["ReviewDecision"]] = relationship("ReviewDecision", back_populates="draft")


class ReviewDecision(BaseModel):
    """Formal audit trail of editorial approval or rejection."""
    __tablename__ = "notice_review_decisions"

    draft_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("notice_drafts.id"), nullable=False, index=True
    )
    reviewer_user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(50), nullable=False)  # approved, rejected, revision_requested
    feedback_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    # Relationships
    draft: Mapped["NoticeDraft"] = relationship("NoticeDraft", back_populates="reviews")


class GovernmentNotice(BaseModel, SoftDeleteMixin):
    """Authoritative published government notice entity."""
    __tablename__ = "government_notices"

    title_nepali: Mapped[str] = mapped_column(String(500), nullable=False)
    title_english: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    category: Mapped[str] = mapped_column(String(100), default="general", nullable=False, index=True)
    ward_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    issuer: Mapped[str] = mapped_column(String(255), nullable=False)
    published_date_bs: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    published_date_ad: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    summary_nepali: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary_english: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    priority: Mapped[str] = mapped_column(String(50), default="normal", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="published", nullable=False, index=True)  # published, archived
    original_document_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("notice_documents.id"), nullable=True
    )
    published_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    # Cross-module reference: Canonical post representation in core feed
    # TODO(contract: PostService v1)
    canonical_post_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)


class PublicationRecord(BaseModel):
    """Record of canonical post synchronization and citizen notifications."""
    __tablename__ = "notice_publication_records"

    notice_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("government_notices.id"), nullable=False, index=True
    )
    canonical_post_id: Mapped[str] = mapped_column(String(36), nullable=False)
    published_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    notified_ward: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    channels_dispatched: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # feed, push, sms


class NoticeAuditEvent(BaseModel):
    """Audit event tracking every notice status transition and administrative action."""
    __tablename__ = "notice_audit_events"

    notice_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    from_status: Mapped[str] = mapped_column(String(50), nullable=False)
    to_status: Mapped[str] = mapped_column(String(50), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    request_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    extra_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class HelloSarkarGrievance(BaseModel, SoftDeleteMixin):
    __tablename__ = "hello_sarkar_grievances"

    citizen_user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    sanitized_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    ward_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    severity: Mapped[str] = mapped_column(String(50), default="normal", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="submitted", nullable=False, index=True)
    is_confidential: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hello_sarkar_tracking_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=True, index=True)
    assigned_officer_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
