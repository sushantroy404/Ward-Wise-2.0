# backend/app/modules/notices/__init__.py
"""Government Notices and OCR Extraction Domain Package (Person 3).

Exposes:
- NoticeStatus, NoticeMetadata, NoticeExtractionResult, FieldConfidence
- OCREngine, OCRDocumentResult, OCRPageResult
- TesseractEngine, GeminiVisionEngine, FakeEngine
- NoticePostProcessingService
- Date parsing and Devanagari normalization utilities
"""

from backend.app.modules.notices.date_parser import (
    ad_to_bs,
    bs_to_ad,
    normalize_date_pair,
    parse_ad_date,
    parse_bs_date,
)
from backend.app.modules.notices.domain_schemas import (
    FieldConfidence,
    NoticeContact,
    NoticeExtractionResult,
    NoticeMetadata,
    NoticeStatus,
    can_transition,
    validate_notice_transition,
)
from backend.app.modules.notices.fake_engine import FakeEngine
from backend.app.modules.notices.gemini_vision_engine import GeminiVisionEngine
from backend.app.modules.notices.normalization import (
    detect_script,
    latin_to_nepali_digits,
    nepali_to_latin_digits,
    normalize_devanagari_text,
)
from backend.app.modules.notices.ocr_engine import (
    OCREngine,
    OCRDocumentResult,
    OCRPageResult,
)
from backend.app.modules.notices.post_processing import (
    NoticePostProcessingService,
    StructuredNoticeFields,
)
from backend.app.modules.notices.tesseract_engine import TesseractEngine

__all__ = [
    "NoticeStatus",
    "can_transition",
    "validate_notice_transition",
    "NoticeMetadata",
    "NoticeContact",
    "NoticeExtractionResult",
    "FieldConfidence",
    "OCREngine",
    "OCRDocumentResult",
    "OCRPageResult",
    "TesseractEngine",
    "GeminiVisionEngine",
    "FakeEngine",
    "NoticePostProcessingService",
    "StructuredNoticeFields",
    "parse_bs_date",
    "parse_ad_date",
    "bs_to_ad",
    "ad_to_bs",
    "normalize_date_pair",
    "nepali_to_latin_digits",
    "latin_to_nepali_digits",
    "normalize_devanagari_text",
    "detect_script",
]
