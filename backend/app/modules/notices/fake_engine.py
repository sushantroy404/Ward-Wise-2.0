"""Fake OCR Engine for deterministic testing and offline development."""

from typing import Any, Dict, List, Optional
from backend.app.modules.notices.normalization import detect_script, normalize_devanagari_text
from backend.app.modules.notices.ocr_engine import DocumentInput, OCRDocumentResult, OCRPageResult


class FakeEngine:
    """Configurable Fake OCR Engine for tests."""

    def __init__(
        self,
        canned_pages: Optional[List[Dict[str, Any]]] = None,
        confidence: float = 0.95,
        warnings: Optional[List[str]] = None,
        should_fail: bool = False,
    ):
        self.canned_pages = canned_pages
        self.confidence = confidence
        self.warnings = warnings or []
        self.should_fail = should_fail
        self.call_history: List[Dict[str, Any]] = []

    async def extract(
        self,
        document_bytes_or_stream: DocumentInput,
        mime: str,
        languages: Optional[List[str]] = None,
    ) -> OCRDocumentResult:
        self.call_history.append({"mime": mime, "languages": languages})

        if self.should_fail:
            raise RuntimeError("FakeEngine configured to fail")

        if self.canned_pages:
            pages = []
            for p in self.canned_pages:
                text = normalize_devanagari_text(p.get("text", ""))
                script, ratio = detect_script(text)
                pages.append(
                    OCRPageResult(
                        page_number=p.get("page_number", 1),
                        text=text,
                        confidence=p.get("confidence", self.confidence),
                        layout_hints=p.get("layout_hints", {"devanagari_ratio": ratio}),
                        detected_script=script,
                    )
                )
        else:
            default_text = (
                "काठमाडौं महानगरपालिका\n"
                "वडा नं. ४ को कार्यालय\n"
                "बालुवाटार, काठमाडौं\n\n"
                "पत्र संख्या: २०८१/०८२\n"
                "चलानी नं: ४५२\n"
                "मिति: २०८१-०१-१५\n\n"
                "विषय: खानेपानी पाइपलाइन मर्मत सम्बन्धी सूचना\n\n"
                "यस वडा नं ४ अन्तर्गत बालुवाटार क्षेत्रमा खानेपानी पाइपलाइन मर्मत कार्य हुने भएकोले "
                "मिति २०८१-०१-२० सम्म खानेपानी आपूर्ति अवरुद्ध रहने व्यहोरा जानकारी गराइन्छ। "
                "सम्पर्क: ०१-४४१२३४५"
            )
            script, ratio = detect_script(default_text)
            pages = [
                OCRPageResult(
                    page_number=1,
                    text=default_text,
                    confidence=self.confidence,
                    layout_hints={"header": "काठमाडौं महानगरपालिका", "devanagari_ratio": ratio},
                    detected_script=script,
                )
            ]

        raw = "\n\n".join(p.text for p in pages)
        return OCRDocumentResult(
            pages=pages,
            raw_text=raw,
            overall_confidence=self.confidence,
            engine_name="FakeEngine",
            pages_count=len(pages),
            warnings=self.warnings,
        )
