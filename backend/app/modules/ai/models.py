"""AI Usage tracking models and persistence.

Stores structured telemetry for AI consumption: token counts, latencies,
features, status codes, request IDs, and models.
DOES NOT store raw prompts or responses to ensure PII safety.
"""

from datetime import datetime, timezone
import uuid
from typing import Optional
from sqlalchemy import Column, DateTime, Integer, Float, String, Text, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.models.base import BaseModel


class AIUsageRecord(BaseModel):
    """Canonical model for tracking individual AI provider calls and usage."""

    __tablename__ = "ai_usage_records"

    # User ID: nullable for anonymous or system-level invocations
    user_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    # Feature category e.g. "notice_ocr", "civic_qa", "grievance_classification", "insights"
    feature: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    # Model name e.g. "gemini-2.5-flash", "gemini-1.5-pro", "fake-model"
    model: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
    )

    # Token counters
    input_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    output_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    # Latency in seconds (floating point)
    latency: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    # Invocation status: 'success', 'rate_limited', 'quota_exceeded', 'error'
    status: Mapped[str] = mapped_column(
        String(32),
        default="success",
        nullable=False,
        index=True,
    )

    # Error code if call failed (e.g. 'QUOTA_EXCEEDED', 'KILL_SWITCH', 'TIMEOUT')
    error_code: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
    )

    # Request ID correlating to the API or background trace
    request_id: Mapped[str] = mapped_column(
        String(64),
        default=lambda: str(uuid.uuid4()),
        nullable=False,
        index=True,
    )

    # Metadata hash or redacted metadata JSON (STRICTLY NO RAW PROMPT OR RESPONSE)
    metadata_hash: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
    )


# Indexes for high-frequency queries
Index("ix_ai_usage_user_feature_created", AIUsageRecord.user_id, AIUsageRecord.feature, AIUsageRecord.created_at)
Index("ix_ai_usage_feature_status_created", AIUsageRecord.feature, AIUsageRecord.status, AIUsageRecord.created_at)
