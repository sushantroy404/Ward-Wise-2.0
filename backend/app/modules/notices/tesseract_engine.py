"""Tesseract OCR Engine implementation.

Features:
- Handles PDF (native text layer extraction via pypdf first, rasterization fallback if empty).
- Handles images (PNG, JPEG, WebP, TIFF) via PIL and pytesseract (if available) with graceful fallback.
- Devanagari unicode normalization on extracted text.
- Language configuration (e.g. ['nep', 'eng']).
"""

import io
import logging
from typing import Any, BinaryIO, Dict, List, Optional, Union
import pypdf
from PIL import Image

from backend.app.modules.notices.normalization import detect_script, normalize_devanagari_text
from backend.app.modules.notices.ocr_engine import DocumentInput, OCRDocumentResult, OCRPageResult

logger = logging.getLogger("wardwise.ocr.tesseract")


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


class TesseractEngine:
    """Tesseract OCR Engine implementation with PDF text layer + image OCR."""

    def __init__(self, tesseract_cmd: Optional[str] = None):
        self.tesseract_cmd = tesseract_cmd
        self._pytesseract = None
        self._init_tesseract()

    def _init_tesseract(self) -> None:
        try:
            import pytesseract
            self._pytesseract = pytesseract
            if self.tesseract_cmd:
                pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
        except ImportError:
            self._pytesseract = None
            logger.info("pytesseract is not installed; TesseractEngine will operate in native PDF text mode.")

    async def extract(
        self,
        document_bytes_or_stream: DocumentInput,
        mime: str,
        languages: Optional[List[str]] = None,
    ) -> OCRDocumentResult:
        doc_bytes = _read_bytes(document_bytes_or_stream)
        langs = languages or ["nep", "eng"]
        lang_str = "+".join(langs)

        mime_clean = mime.lower().split(";")[0].strip()

        if mime_clean == "application/pdf":
            return self._extract_pdf(doc_bytes, lang_str)
        elif mime_clean.startswith("image/"):
            return self._extract_image(doc_bytes, lang_str)
        else:
            raise ValueError(f"Unsupported MIME type for OCR: '{mime}'")

    def _extract_pdf(self, pdf_bytes: bytes, lang_str: str) -> OCRDocumentResult:
        pages: List[OCRPageResult] = []
        warnings: List[str] = []

        try:
            reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
            total_pages = len(reader.pages)

            for idx, page in enumerate(reader.pages, start=1):
                raw_extracted = page.extract_text() or ""
                normalized_text = normalize_devanagari_text(raw_extracted)

                # If text layer yielded meaningful content
                if len(normalized_text.strip()) > 10:
                    script, ratio = detect_script(normalized_text)
                    pages.append(
                        OCRPageResult(
                            page_number=idx,
                            text=normalized_text,
                            confidence=0.92,  # Direct digital PDF text is high confidence
                            layout_hints={
                                "source": "pdf_text_layer",
                                "char_count": len(normalized_text),
                                "devanagari_ratio": ratio,
                            },
                            detected_script=script,
                        )
                    )
                else:
                    # PDF text layer was blank or scanned -> Attempt OCR rasterization
                    warnings.append(f"Page {idx} has no native text layer; raster OCR attempted.")
                    ocr_page = self._ocr_scanned_pdf_page(page, idx, lang_str)
                    pages.append(ocr_page)

        except Exception as e:
            logger.error(f"Error parsing PDF text layer: {str(e)}")
            warnings.append(f"PDF structure read warning: {str(e)}")

        all_text = "\n\n".join(p.text for p in pages if p.text)
        avg_conf = sum(p.confidence for p in pages) / max(len(pages), 1)

        return OCRDocumentResult(
            pages=pages,
            raw_text=all_text,
            overall_confidence=round(avg_conf, 2),
            engine_name="TesseractEngine",
            pages_count=len(pages),
            warnings=warnings,
        )

    def _ocr_scanned_pdf_page(self, page: Any, page_number: int, lang_str: str) -> OCRPageResult:
        """Rasterize images contained in PDF page and run OCR."""
        page_texts: List[str] = []
        confidences: List[float] = []

        if hasattr(page, "images") and page.images:
            for img_file in page.images:
                try:
                    img = Image.open(io.BytesIO(img_file.data))
                    text, conf = self._run_tesseract_on_image(img, lang_str)
                    if text:
                        page_texts.append(text)
                        confidences.append(conf)
                except Exception as ex:
                    logger.debug(f"Failed extracting image from PDF page {page_number}: {ex}")

        combined_text = normalize_devanagari_text(" ".join(page_texts))
        avg_c = sum(confidences) / max(len(confidences), 1) if confidences else 0.40
        script, ratio = detect_script(combined_text)

        return OCRPageResult(
            page_number=page_number,
            text=combined_text,
            confidence=round(avg_c, 2),
            layout_hints={"source": "pdf_embedded_image_ocr", "devanagari_ratio": ratio},
            detected_script=script,
        )

    def _extract_image(self, image_bytes: bytes, lang_str: str) -> OCRDocumentResult:
        try:
            image = Image.open(io.BytesIO(image_bytes))
            text, conf = self._run_tesseract_on_image(image, lang_str)
            normalized = normalize_devanagari_text(text)
            script, ratio = detect_script(normalized)

            page = OCRPageResult(
                page_number=1,
                text=normalized,
                confidence=round(conf, 2),
                layout_hints={
                    "width": image.width,
                    "height": image.height,
                    "format": image.format,
                    "devanagari_ratio": ratio,
                },
                detected_script=script,
            )

            return OCRDocumentResult(
                pages=[page],
                raw_text=normalized,
                overall_confidence=round(conf, 2),
                engine_name="TesseractEngine",
                pages_count=1,
                warnings=[] if conf >= 0.6 else ["Low confidence OCR image output"],
            )
        except Exception as e:
            logger.error(f"Image OCR failure: {str(e)}")
            return OCRDocumentResult(
                pages=[],
                raw_text="",
                overall_confidence=0.0,
                engine_name="TesseractEngine",
                pages_count=0,
                warnings=[f"Image decode or OCR error: {str(e)}"],
            )

    def _run_tesseract_on_image(self, image: Image.Image, lang_str: str) -> tuple[str, float]:
        if not self._pytesseract:
            # Fallback when pytesseract binary is not installed in the execution environment
            return ("", 0.0)

        try:
            # Use image_to_data for confidence extraction
            data = self._pytesseract.image_to_data(image, lang=lang_str, output_type=self._pytesseract.Output.DICT)
            confs = [float(c) for c in data.get("conf", []) if str(c).isnumeric() and float(c) > 0]
            avg_conf = (sum(confs) / max(len(confs), 1)) / 100.0 if confs else 0.70

            text = self._pytesseract.image_to_string(image, lang=lang_str)
            return (text, min(1.0, max(0.0, avg_conf)))
        except Exception as e:
            logger.warning(f"pytesseract image_to_string failed: {e}")
            return ("", 0.0)
