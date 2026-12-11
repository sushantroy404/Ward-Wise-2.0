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
]
