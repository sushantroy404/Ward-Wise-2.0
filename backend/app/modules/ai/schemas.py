# backend/app/modules/ai/schemas.py
"""Pydantic schemas for AI operations, document extraction, civic insights, and Q&A."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class FieldExtractionConfidence(BaseModel):
    """Field-level extraction confidence score and validation warning."""
    value: Optional[Any] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Confidence score from 0.0 to 1.0")
    warning: Optional[str] = Field(default=None, description="Warning if field extraction is uncertain or ambigious")


class NoticeExtractionResultSchema(BaseModel):
    """Structured extraction result from a government notice document."""
    title_nepali: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    title_english: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    ward_number: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    issuer: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    published_date_bs: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    published_date_ad: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    category: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    priority: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    summary_nepali: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    summary_english: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    action_deadline_bs: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    action_required: FieldExtractionConfidence = Field(default_factory=FieldExtractionConfidence)
    eligible_wards: List[int] = Field(default_factory=list)
    raw_ocr_text: Optional[str] = None
    overall_confidence: float = 0.0
    extraction_warnings: List[str] = Field(default_factory=list)


class DocumentExtractionRequest(BaseModel):
    """Request payload for on-demand document extraction."""
    document_url: Optional[str] = None
    mime_type: str = "application/pdf"
    language_hint: str = "ne"  # Nepali or English


class CivicQARequest(BaseModel):
    """Citizen inquiry request concerning ward services, notices, or procedures."""
    question: str = Field(min_length=3, max_length=1000)
    ward_number: Optional[int] = None
    language: str = Field(default="ne", description="'ne' for Nepali, 'en' for English")
    conversation_id: Optional[str] = None


class CivicQASource(BaseModel):
    """Source reference supporting the AI answer."""
    id: str
    title: str
    source_type: str  # notice, grievance, citizen_charter, ward_profile
    url: Optional[str] = None


class CivicQAResponse(BaseModel):
    """Grounded AI answer for citizen inquiry."""
    answer: str
    confidence: float = 1.0
    sources: List[CivicQASource] = Field(default_factory=list)
    suggested_followups: List[str] = Field(default_factory=list)
    disclaimer: str = "This information is AI-generated based on official ward notices. For authoritative confirmation, contact your Ward Office."


class TrendingTopic(BaseModel):
    """Trending citizen issue or topic in ward."""
    topic: str
    mentions_count: int
    sentiment: str  # positive, neutral, negative, urgent
    category: str


class CivicInsightsResponse(BaseModel):
    """Aggregated civic trends and citizen sentiment summary."""
    ward_number: Optional[int] = None
    time_window_days: int = 7
    executive_summary: str
    trending_topics: List[TrendingTopic] = Field(default_factory=list)
    top_grievance_categories: List[str] = Field(default_factory=list)
    recommended_ward_actions: List[str] = Field(default_factory=list)
    generated_at: str


class GrievancePrefillSchema(BaseModel):
    """Structured prefill data extracted from user description or photo."""
    suggested_title: str
    suggested_category: str
    suggested_ward: Optional[int] = None
    department: Optional[str] = None
    severity: str = "normal"  # low, normal, high, critical
    sanitized_description: str
    detected_pii: List[str] = Field(default_factory=list)
    safety_advisory: Optional[str] = None
