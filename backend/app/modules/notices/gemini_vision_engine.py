"""Gemini Vision OCR Engine Implementation.

Routes multimodal document OCR through the single AIProvider interface
(GeminiAdapter / FakeProvider), ensuring single provider pattern compliance.
"""

import io
import logging
from typing import Any, List, Optional
from pydantic import BaseModel, Field

from backend.app.modules.ai.protocols import AIProvider, ModelConfig
from backend.app.modules.notices.normalization import detect_script, normalize_devanagari_text
from backend.app.modules.notices.ocr_engine import DocumentInput, OCRDocumentResult, OCRPageResult

logger = logging.getLogger("wardwise.ocr.gemini")


class GeminiVisionPageText(BaseModel):
    page_number: int = 1
    extracted_text: str = ""
    estimated_confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    detected_orientation_degrees: int = 0
    header_found: Optional[str] = None
    notable_entities: List[str] = Field(default_factory=list)


class GeminiVisionOCRSchema(BaseModel):
    pages: List[GeminiVisionPageText] = Field(default_factory=list)
    full_document_text: str = ""
    primary_language: str = "ne"
    overall_confidence: float = 0.85
    warnings: List[str] = Field(default_factory=list)


def _read_bytes(input_data: DocumentInput) -> bytes:
    if isinstance(input_data, bytes):
        return input_data
    if hasattr(input_data, "read"):
        current_pos = input_data.tell() if hasattr(input_data, "tell") else 0
        data = input_data.read()
        if hasattr(input_data, "seek"):
            input_data.seek(current_pos)
        return data
    raise ValueError("Invalid document input: expected bytes or stream")


class GeminiVisionEngine:
    """Gemini Vision Multimodal OCR Engine wrapping the configured AIProvider."""

    def __init__(self, provider: AIProvider):
        self.provider = provider

    async def extract(
        self,
        document_bytes_or_stream: DocumentInput,
        mime: str,
        languages: Optional[List[str]] = None,
    ) -> OCRDocumentResult:
        doc_bytes = _read_bytes(document_bytes_or_stream)
        clean_mime = mime.lower().split(";")[0].strip()

        prompt = (
            "You are an expert OCR engine for official government notices in Nepal. "
            "Extract all text verbatim preserving paragraph breaks, headers, dates (in Bikram Sambat and AD), "
            "chalani/patra sankhya, and signatures. "
            "Output the transcription per page with confidence scores."
        )

        try:
            # Invoking multimodal extraction via AIProvider
            res = await self.provider.extract_document_data(
                file_bytes=doc_bytes,
                mime_type=clean_mime,
                extraction_schema=GeminiVisionOCRSchema,
                instructions=prompt,
                config=ModelConfig(temperature=0.1, max_output_tokens=4096),
            )

            ocr_pages: List[OCRPageResult] = []
            for p in res.pages:
                norm_text = normalize_devanagari_text(p.extracted_text)
                script, ratio = detect_script(norm_text)
                ocr_pages.append(
                    OCRPageResult(
                        page_number=p.page_number,
                        text=norm_text,
                        confidence=p.estimated_confidence,
                        layout_hints={
                            "orientation": p.detected_orientation_degrees,
                            "header": p.header_found,
                            "entities": p.notable_entities,
                            "devanagari_ratio": ratio,
                        },
                        detected_script=script,
                    )
                )

            full_text = normalize_devanagari_text(res.full_document_text or "\n\n".join(p.text for p in ocr_pages))

            return OCRDocumentResult(
                pages=ocr_pages,
                raw_text=full_text,
                overall_confidence=res.overall_confidence,
                engine_name="GeminiVisionEngine",
                pages_count=len(ocr_pages) if ocr_pages else 1,
                warnings=res.warnings,
            )

        except Exception as e:
            logger.error(f"Gemini Vision extraction failed: {str(e)}")
            return OCRDocumentResult(
                pages=[],
                raw_text="",
                overall_confidence=0.0,
                engine_name="GeminiVisionEngine",
                pages_count=0,
                warnings=[f"Gemini Vision error: {str(e)}"],
            )
