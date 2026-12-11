# backend/app/modules/ai/__init__.py
"""AI and LLM integration module for WardWise.

Provides typed protocols, schemas, adapters, and fake providers for Gemini
multimodal OCR, civic Q&A, and content summarization.
"""

from backend.app.modules.ai.protocols import AIProvider, ModelConfig
from backend.app.modules.ai.fake_provider import FakeProvider
from backend.app.modules.ai.schemas import (
    CivicInsightsResponse,
    CivicQARequest,
    CivicQAResponse,
    DocumentExtractionRequest,
    NoticeExtractionResultSchema,
    GrievancePrefillSchema,
    FieldExtractionConfidence,
)
from backend.app.modules.ai.models import AIUsageRecord
from backend.app.modules.ai.usage_schemas import (
    AIUsageRecordBase,
    AIUsageRecordCreate,
    AIUsageRecordResponse,
    AIUsageSummary,
    AIUserUsageSummary,
    AILimitsConfig,
)
from backend.app.modules.ai.limits_service import (
    AILimitsService,
    ai_limits_service,
    AIQuotaExceededException,
    AIKillSwitchException,
)
from backend.app.modules.ai.tracking_provider import UsageTrackingProvider

__all__ = [
    "AIProvider",
    "ModelConfig",
    "FakeProvider",
    "CivicInsightsResponse",
    "CivicQARequest",
    "CivicQAResponse",
    "DocumentExtractionRequest",
    "NoticeExtractionResultSchema",
    "GrievancePrefillSchema",
    "FieldExtractionConfidence",
    "AIUsageRecord",
    "AIUsageRecordBase",
    "AIUsageRecordCreate",
    "AIUsageRecordResponse",
    "AIUsageSummary",
    "AIUserUsageSummary",
    "AILimitsConfig",
    "AILimitsService",
    "ai_limits_service",
    "AIQuotaExceededException",
    "AIKillSwitchException",
    "UsageTrackingProvider",
]
