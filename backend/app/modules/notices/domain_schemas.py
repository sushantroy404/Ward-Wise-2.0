"""NoticeStatus State Machine and Notice Domain Schemas.

Requirement 1:
- NoticeStatus state machine with validated transitions:
  uploaded -> processing -> extracted -> drafted -> in_review -> approved -> published -> archived
                                                 -> rejected -> drafted
- NoticeMetadata (title ne/en, issuing authority, ward/municipality, notice date in BS and AD,
  category, deadline, reference number, contact)
- ExtractionResult with per-field confidence, warnings, source page/region, and extractor version.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from backend.app.modules.notices.date_parser import normalize_date_pair


class NoticeStatus(str, Enum):
    """Lifecycle states of an official government notice."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    EXTRACTED = "extracted"
    DRAFTED = "drafted"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHED = "published"
    ARCHIVED = "archived"


# Permissible transitions map
PERMISSIBLE_TRANSITIONS: Dict[NoticeStatus, Set[NoticeStatus]] = {
    NoticeStatus.UPLOADED: {NoticeStatus.PROCESSING},
    NoticeStatus.PROCESSING: {NoticeStatus.EXTRACTED, NoticeStatus.DRAFTED},
    NoticeStatus.EXTRACTED: {NoticeStatus.DRAFTED},
    NoticeStatus.DRAFTED: {NoticeStatus.IN_REVIEW},
    NoticeStatus.IN_REVIEW: {NoticeStatus.APPROVED, NoticeStatus.REJECTED, NoticeStatus.DRAFTED},
    NoticeStatus.REJECTED: {NoticeStatus.DRAFTED},
    NoticeStatus.APPROVED: {NoticeStatus.PUBLISHED, NoticeStatus.DRAFTED},
    NoticeStatus.PUBLISHED: {NoticeStatus.ARCHIVED},
    NoticeStatus.ARCHIVED: set(),  # Terminal state
}


def can_transition(current: NoticeStatus, target: NoticeStatus) -> bool:
    """Validate whether current state can transition to target state."""
    return target in PERMISSIBLE_TRANSITIONS.get(current, set())


def validate_notice_transition(current: NoticeStatus, target: NoticeStatus) -> None:
    """Enforce state machine transition, raising ValueError if forbidden."""
    if not can_transition(current, target):
        allowed = [s.value for s in PERMISSIBLE_TRANSITIONS.get(current, set())]
        raise ValueError(
            f"Invalid NoticeStatus transition from '{current.value}' to '{target.value}'. "
            f"Permitted next states: {allowed}"
        )


class FieldConfidence(BaseModel):
    """Per-field extraction detail with confidence, source region, and warning."""
    value: Optional[Any] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    warning: Optional[str] = None
    source_page: Optional[int] = None
    source_region: Optional[Dict[str, float]] = Field(
        default=None,
        description="Bounding box coordinates: {x, y, width, height}"
    )

    model_config = ConfigDict(extra="ignore")


class NoticeContact(BaseModel):
    """Contact information for the notice issuer."""
    phone: Optional[str] = None
    email: Optional[str] = None
    official_name: Optional[str] = None
    designation: Optional[str] = None
    office_address: Optional[str] = None


class NoticeMetadata(BaseModel):
    """Comprehensive Notice Metadata (Bilingual, Administrative, Dates)."""
    title_ne: str = Field(min_length=3, max_length=500, description="Title in Nepali (Devanagari)")
    title_en: Optional[str] = Field(default=None, max_length=500, description="Title in English")
    issuing_authority: str = Field(default="Ward Office", min_length=2, max_length=255)
    department: Optional[str] = Field(default=None, max_length=255)
    reference_number: Optional[str] = Field(default=None, max_length=100, description="Official chalani/patra sankhya")
    ward_number: Optional[int] = Field(default=None, ge=1, le=35)
    municipality: Optional[str] = Field(default="Kathmandu Metropolitan City", max_length=150)
    category: str = Field(default="general", max_length=100)
    priority: str = Field(default="normal", description="low, normal, high, urgent")
    
    # Dates
    notice_date_bs: Optional[str] = Field(default=None, description="Date in BS: YYYY-MM-DD")
    notice_date_ad: Optional[date] = Field(default=None, description="Date in AD: YYYY-MM-DD")
    deadline_bs: Optional[str] = Field(default=None, description="Action deadline in BS")
    deadline_ad: Optional[date] = Field(default=None, description="Action deadline in AD")
    
    # Content summaries
    summary_ne: Optional[str] = None
    summary_en: Optional[str] = None
    contact: Optional[NoticeContact] = Field(default_factory=NoticeContact)

    @model_validator(mode="after")
    def harmonize_dates(self) -> "NoticeMetadata":
        # Harmonize notice date
        if self.notice_date_bs or self.notice_date_ad:
            bs_str, ad_val, warn = normalize_date_pair(self.notice_date_bs, self.notice_date_ad)
            self.notice_date_bs = bs_str
            self.notice_date_ad = ad_val

        # Harmonize deadline date
        if self.deadline_bs or self.deadline_ad:
            d_bs, d_ad, warn = normalize_date_pair(self.deadline_bs, self.deadline_ad)
            self.deadline_bs = d_bs
            self.deadline_ad = d_ad

        return self


class NoticeExtractionResult(BaseModel):
    """Complete extraction result model with per-field confidence, warnings, and provenance."""
    title_ne: FieldConfidence = Field(default_factory=FieldConfidence)
    title_en: FieldConfidence = Field(default_factory=FieldConfidence)
    issuing_authority: FieldConfidence = Field(default_factory=FieldConfidence)
    reference_number: FieldConfidence = Field(default_factory=FieldConfidence)
    ward_number: FieldConfidence = Field(default_factory=FieldConfidence)
    municipality: FieldConfidence = Field(default_factory=FieldConfidence)
    category: FieldConfidence = Field(default_factory=FieldConfidence)
    notice_date_bs: FieldConfidence = Field(default_factory=FieldConfidence)
    notice_date_ad: FieldConfidence = Field(default_factory=FieldConfidence)
    deadline_bs: FieldConfidence = Field(default_factory=FieldConfidence)
    deadline_ad: FieldConfidence = Field(default_factory=FieldConfidence)
    contact: FieldConfidence = Field(default_factory=FieldConfidence)
    summary_ne: FieldConfidence = Field(default_factory=FieldConfidence)
    summary_en: FieldConfidence = Field(default_factory=FieldConfidence)

    raw_text: Optional[str] = None
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    warnings: List[str] = Field(default_factory=list)
    extractor_version: str = Field(default="notice-extractor-v1.0")
    pages_processed: int = Field(default=1, ge=1)
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(from_attributes=True)
