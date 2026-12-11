# backend/app/modules/notices/schemas.py
"""Pydantic schemas for Government Notices and Hello Sarkar Grievances.

Fully aligned with frontend TypeScript interfaces in:
- frontend/src/features/government-notices/types.ts
- frontend/src/features/hello-sarkar/types.ts
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


# ==============================================================================
# Government Notice Schemas
# ==============================================================================

class NoticeDocumentUploadResponse(BaseModel):
    """Response after raw notice document upload."""
    document_id: str
    filename: str
    storage_path: str
    mime_type: str
    file_size_bytes: int
    checksum_sha256: str
    uploaded_at: datetime


class NoticeExtractionStartResponse(BaseModel):
    """Response when async extraction job is scheduled via JobQueue."""
    job_id: str
    document_id: str
    status: str = "queued"


class GovernmentNoticeBase(BaseModel):
    title_nepali: str = Field(min_length=3, max_length=500)
    title_english: Optional[str] = Field(default=None, max_length=500)
    category: str = Field(default="general")
    ward_number: Optional[int] = None
    issuer: str = Field(default="Ward Office")
    published_date_bs: Optional[str] = None
    published_date_ad: Optional[datetime] = None
    summary_nepali: Optional[str] = None
    summary_english: Optional[str] = None
    priority: str = Field(default="normal")  # low, normal, high, urgent


class GovernmentNoticeCreate(GovernmentNoticeBase):
    """Payload to create notice directly or convert from approved draft."""
    original_document_id: Optional[str] = None
    draft_id: Optional[str] = None


class GovernmentNoticeUpdate(BaseModel):
    title_nepali: Optional[str] = None
    title_english: Optional[str] = None
    category: Optional[str] = None
    ward_number: Optional[int] = None
    issuer: Optional[str] = None
    summary_nepali: Optional[str] = None
    summary_english: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None


class GovernmentNoticeResponse(GovernmentNoticeBase):
    """Authoritative notice representation for API consumers."""
    id: str
    status: str
    original_document_id: Optional[str] = None
    published_by_user_id: str
    published_at: datetime
    created_at: datetime
    updated_at: datetime
    canonical_post_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class NoticeFilterParams(BaseModel):
    """Query parameters for filtering notices."""
    ward_number: Optional[int] = None
    category: Optional[str] = None
    search: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = "published"
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)


class NoticeReviewRequest(BaseModel):
    """Editorial decision payload submitted by reviewer."""
    decision: str = Field(description="approved, rejected, revision_requested")
    feedback_notes: Optional[str] = None


class NoticeReviewResponse(BaseModel):
    id: str
    draft_id: str
    reviewer_user_id: str
    decision: str
    feedback_notes: Optional[str] = None
    reviewed_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==============================================================================
# Hello Sarkar Grievance Schemas
# ==============================================================================

class GrievanceCreateRequest(BaseModel):
    """Citizen grievance submission payload."""
    title: str = Field(min_length=5, max_length=255)
    description: str = Field(min_length=10)
    category: str
    ward_number: Optional[int] = None
    department: Optional[str] = None
    severity: str = "normal"
    is_confidential: bool = False
    evidence_urls: List[str] = Field(default_factory=list)


class GrievanceStatusUpdateRequest(BaseModel):
    """Official status update on citizen grievance."""
    status: str = Field(description="under_review, assigned, in_progress, resolved, rejected")
    assigned_officer_name: Optional[str] = None
    resolution_notes: Optional[str] = None


class GrievanceResponse(BaseModel):
    """Citizen grievance representation."""
    id: str
    citizen_user_id: str
    title: str
    description: str
    sanitized_description: Optional[str] = None
    category: str
    ward_number: Optional[int] = None
    department: Optional[str] = None
    severity: str
    status: str
    is_confidential: bool
    hello_sarkar_tracking_id: Optional[str] = None
    assigned_officer_name: Optional[str] = None
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
