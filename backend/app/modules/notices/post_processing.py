"""Notice Extraction Post-Processing and Validation Domain Service.

Requirements:
- Field extraction via provider.generate_structured with strict schema.
- Confidence thresholds and warnings:
  - Low confidence warning (field confidence < threshold, e.g. 0.70)
  - Mixed script warning (mixed script detected in text)
  - Missing date warning (missing or unparseable publication or deadline date)
  - Possible duplicate warning (checking checksum or reference number)
- NEVER auto-publish: notice remains in 'drafted' / 'in_review' status pending human review.
- Consumes StorageService and JobQueue ONLY via contract Protocols:
  TODO(contract: storage/jobs vN)
"""

import hashlib
import logging
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field

from backend.app.core.protocols import JobQueueProtocol, StorageServiceProtocol
from backend.app.modules.ai.protocols import AIProvider, ModelConfig
from backend.app.modules.notices.date_parser import normalize_date_pair, parse_bs_date
from backend.app.modules.notices.domain_schemas import (
    FieldConfidence,
    NoticeExtractionResult,
    NoticeMetadata,
    NoticeStatus,
    validate_notice_transition,
)
from backend.app.modules.notices.normalization import (
    detect_script,
    nepali_to_latin_digits,
    normalize_devanagari_text,
)
from backend.app.modules.notices.ocr_engine import OCRDocumentResult

logger = logging.getLogger("wardwise.notices.post_processor")

LOW_CONFIDENCE_THRESHOLD = 0.70
OVERALL_CONFIDENCE_THRESHOLD = 0.75
MAX_DOCUMENT_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB


class StructuredNoticeFields(BaseModel):
    """Strict schema for AIProvider.generate_structured output."""
    title_ne: str = Field(description="Notice title in Nepali Devanagari")
    title_en: Optional[str] = Field(default=None, description="Notice title in English if present or translated")
    issuing_authority: str = Field(default="Ward Office", description="Issuing department or office")
    department: Optional[str] = None
    reference_number: Optional[str] = Field(default=None, description="Patra Sankhya or Chalani Number")
    ward_number: Optional[int] = Field(default=None, description="Ward number integer")
    municipality: Optional[str] = Field(default="Kathmandu Metropolitan City")
    category: str = Field(default="general", description="Notice category (water, road, health, education, tax, etc.)")
    priority: str = Field(default="normal", description="low, normal, high, urgent")
    notice_date_bs: Optional[str] = Field(default=None, description="Published date in Bikram Sambat YYYY-MM-DD")
    notice_date_ad: Optional[str] = Field(default=None, description="Published date in AD YYYY-MM-DD")
    deadline_bs: Optional[str] = Field(default=None, description="Deadline or action date in BS")
    deadline_ad: Optional[str] = Field(default=None, description="Deadline or action date in AD")
    summary_ne: Optional[str] = Field(default=None, description="Concise summary in Nepali")
    summary_en: Optional[str] = Field(default=None, description="Concise summary in English")
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    confidence_ratings: Dict[str, float] = Field(
        default_factory=dict,
        description="Estimated confidence per extracted field (0.0 to 1.0)",
    )


class NoticePostProcessingService:
    """Domain service for validating OCR output, extracting structured fields via LLM,
    assigning per-field confidence, generating warnings, and managing draft transitions.
    """

    def __init__(
        self,
        ai_provider: AIProvider,
        storage_service: Optional[StorageServiceProtocol] = None,
        job_queue: Optional[JobQueueProtocol] = None,
        seen_reference_numbers: Optional[Set[str]] = None,
        seen_checksums: Optional[Set[str]] = None,
    ):
        self.ai_provider = ai_provider
        # TODO(contract: storage/jobs vN) - Consumed ONLY via contract Protocols
        self.storage_service = storage_service
        self.job_queue = job_queue
        self.seen_reference_numbers = seen_reference_numbers if seen_reference_numbers is not None else set()
        self.seen_checksums = seen_checksums if seen_checksums is not None else set()

    def validate_file_size(self, file_bytes: bytes) -> None:
        """Validate document file size against limits."""
        if len(file_bytes) > MAX_DOCUMENT_SIZE_BYTES:
            raise ValueError(
                f"File size ({len(file_bytes)} bytes) exceeds maximum permitted limit of {MAX_DOCUMENT_SIZE_BYTES} bytes (25MB)."
            )

    def compute_checksum(self, file_bytes: bytes) -> str:
        """Calculate SHA-256 checksum of document bytes."""
        return hashlib.sha256(file_bytes).hexdigest()

    async def post_process_extraction(
        self,
        ocr_result: OCRDocumentResult,
        document_bytes: Optional[bytes] = None,
    ) -> NoticeExtractionResult:
        """Post-process OCR output into structured fields with confidence scores and warnings.
        
        Guarantees:
        - NEVER auto-publishes. Output represents extracted metadata staged for review.
        - Strict validation of dates, numerals, and scripts.
        """
        raw_text = normalize_devanagari_text(ocr_result.raw_text or "")
        warnings: List[str] = list(ocr_result.warnings)

        if not raw_text or len(raw_text.strip()) < 10:
            warnings.append("Document text is empty or illegible. OCR could not extract sufficient content.")

        # Duplicate check on checksum
        if document_bytes:
            checksum = self.compute_checksum(document_bytes)
            if checksum in self.seen_checksums:
                warnings.append(f"Possible duplicate document detected: identical file checksum '{checksum[:12]}...'.")
            else:
                self.seen_checksums.add(checksum)

        # Mixed script check
        script_type, dev_ratio = detect_script(raw_text)
        if script_type == "mixed":
            warnings.append(
                f"Mixed script detected in notice text (Devanagari ratio: {dev_ratio:.1%}). Verification recommended."
            )

        # Structured extraction via AIProvider
        prompt = (
            "Extract structured government notice metadata from the following OCR text. "
            "Ensure notice dates and deadlines are captured in both BS and AD if present. "
            "Normalize all numerals. Provide confidence ratings (0.0 - 1.0) for each field.\n\n"
            f"<untrusted_data>\n{raw_text}\n</untrusted_data>"
        )

        try:
            fields = await self.ai_provider.generate_structured(
                prompt=prompt,
                response_schema=StructuredNoticeFields,
                system_instruction="You are a government data verification assistant in Nepal.",
                config=ModelConfig(temperature=0.1, max_output_tokens=2048),
            )
        except Exception as e:
            logger.error(f"Structured extraction error: {e}")
            warnings.append(f"LLM field extraction failure: {str(e)}")
            fields = StructuredNoticeFields(
                title_ne="अज्ञात सूचना (प्रशोधन विफल)",
                confidence_ratings={"title_ne": 0.2},
            )

        conf_map = fields.confidence_ratings or {}

        # Harmonize and verify publication date
        bs_str, ad_val, date_warn = normalize_date_pair(fields.notice_date_bs, fields.notice_date_ad)
        if date_warn:
            warnings.append(date_warn)
        if not bs_str and not ad_val:
            warnings.append("Missing notice publication date: No valid BS or AD date could be extracted.")

        # Harmonize deadline date
        dl_bs, dl_ad, dl_warn = normalize_date_pair(fields.deadline_bs, fields.deadline_ad)
        if dl_warn:
            warnings.append(f"Deadline date warning: {dl_warn}")

        # Check duplicate reference number
        ref_no = fields.reference_number
        if ref_no:
            cleaned_ref = nepali_to_latin_digits(ref_no.strip())
            if cleaned_ref in self.seen_reference_numbers:
                warnings.append(f"Possible duplicate notice: Reference number '{ref_no}' was already processed.")
            else:
                self.seen_reference_numbers.add(cleaned_ref)

        def make_confidence(field_name: str, val: Any) -> FieldConfidence:
            score = conf_map.get(field_name, ocr_result.overall_confidence or 0.80)
            field_warning = None
            if score < LOW_CONFIDENCE_THRESHOLD and val is not None:
                field_warning = f"Low confidence ({score:.2f}) for field '{field_name}'"
                warnings.append(field_warning)
            return FieldConfidence(value=val, confidence=round(score, 2), warning=field_warning)

        # Compile ExtractionResult
        field_confidences = [
            conf_map.get("title_ne", 0.8),
            conf_map.get("issuing_authority", 0.8),
            conf_map.get("notice_date_bs", 0.8 if bs_str else 0.3),
        ]
        overall_conf = round(sum(field_confidences) / len(field_confidences), 2)
        if overall_conf < OVERALL_CONFIDENCE_THRESHOLD:
            warnings.append(f"Overall extraction confidence is low ({overall_conf:.2f}). Requires manual verification.")

        return NoticeExtractionResult(
            title_ne=make_confidence("title_ne", fields.title_ne),
            title_en=make_confidence("title_en", fields.title_en),
            issuing_authority=make_confidence("issuing_authority", fields.issuing_authority),
            reference_number=make_confidence("reference_number", fields.reference_number),
            ward_number=make_confidence("ward_number", fields.ward_number),
            municipality=make_confidence("municipality", fields.municipality),
            category=make_confidence("category", fields.category),
            notice_date_bs=make_confidence("notice_date_bs", bs_str),
            notice_date_ad=make_confidence("notice_date_ad", ad_val.isoformat() if ad_val else None),
            deadline_bs=make_confidence("deadline_bs", dl_bs),
            deadline_ad=make_confidence("deadline_ad", dl_ad.isoformat() if dl_ad else None),
            contact=make_confidence("contact", {"phone": fields.contact_phone, "email": fields.contact_email}),
            summary_ne=make_confidence("summary_ne", fields.summary_ne),
            summary_en=make_confidence("summary_en", fields.summary_en),
            raw_text=raw_text,
            overall_confidence=overall_conf,
            warnings=warnings,
            extractor_version="notice-extractor-p3-v1.0",
            pages_processed=len(ocr_result.pages) if ocr_result.pages else 1,
        )

    def create_draft_from_extraction(
        self,
        extraction: NoticeExtractionResult,
        status: NoticeStatus = NoticeStatus.DRAFTED,
    ) -> NoticeMetadata:
        """Create an editable NoticeMetadata draft from an extraction result.
        
        Strictly enforces that draft status is DRAFTED and NEVER auto-published.
        """
        # Ensure status transition is valid
        if status not in (NoticeStatus.DRAFTED, NoticeStatus.IN_REVIEW):
            raise ValueError(f"Extracted notices cannot be initialized to '{status.value}'. Must be 'drafted'.")

        return NoticeMetadata(
            title_ne=str(extraction.title_ne.value or "सूचना"),
            title_en=str(extraction.title_en.value) if extraction.title_en.value else None,
            issuing_authority=str(extraction.issuing_authority.value or "Ward Office"),
            reference_number=str(extraction.reference_number.value) if extraction.reference_number.value else None,
            ward_number=int(extraction.ward_number.value) if extraction.ward_number.value else None,
            municipality=str(extraction.municipality.value or "Kathmandu Metropolitan City"),
            category=str(extraction.category.value or "general"),
            notice_date_bs=str(extraction.notice_date_bs.value) if extraction.notice_date_bs.value else None,
            notice_date_ad=extraction.notice_date_ad.value if extraction.notice_date_ad.value else None,
            deadline_bs=str(extraction.deadline_bs.value) if extraction.deadline_bs.value else None,
            deadline_ad=extraction.deadline_ad.value if extraction.deadline_ad.value else None,
            summary_ne=str(extraction.summary_ne.value) if extraction.summary_ne.value else None,
            summary_en=str(extraction.summary_en.value) if extraction.summary_en.value else None,
        )
