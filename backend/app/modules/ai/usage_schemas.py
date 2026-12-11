"""Pydantic schemas for AI usage tracking, limits configuration, and reporting."""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class AIUsageRecordBase(BaseModel):
    user_id: Optional[str] = None
    feature: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    latency: float = 0.0
    status: str = "success"
    error_code: Optional[str] = None
    request_id: str
    metadata_hash: Optional[str] = None


class AIUsageRecordCreate(AIUsageRecordBase):
    pass


class AIUsageRecordResponse(AIUsageRecordBase):
    id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AIFeatureLimit(BaseModel):
    feature: str
    daily_token_limit: int
    daily_request_limit: int


class AIUsageSummary(BaseModel):
    total_requests: int
    successful_requests: int
    failed_requests: int
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    average_latency: float
    by_feature: Dict[str, Dict[str, int]]
    by_model: Dict[str, int]


class AIUserUsageSummary(BaseModel):
    user_id: str
    daily_tokens_used: int
    daily_token_limit: int
    daily_requests_used: int
    daily_request_limit: int
    remaining_tokens: int
    remaining_requests: int
    features_used: Dict[str, int]


class AILimitsConfig(BaseModel):
    ai_enabled: bool = True
    ai_daily_limit_per_user: int = 50000  # Default 50k tokens per user per day
    ai_daily_requests_per_user: int = 100  # Default 100 requests per user per day
    ai_feature_limits: Dict[str, Dict[str, int]] = Field(
        default_factory=lambda: {
            "notice_ocr": {"daily_token_limit": 200000, "daily_request_limit": 500},
            "civic_qa": {"daily_token_limit": 100000, "daily_request_limit": 1000},
            "grievance_classification": {"daily_token_limit": 50000, "daily_request_limit": 500},
            "insights": {"daily_token_limit": 150000, "daily_request_limit": 200},
        }
    )
