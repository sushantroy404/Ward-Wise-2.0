# backend/app/modules/ai/fake_provider.py
"""Fake AI provider for automated unit testing and offline development."""

from typing import Any, Dict, List, Optional, Type, TypeVar
import json
from pydantic import BaseModel
from backend.app.modules.ai.protocols import AIProvider, ModelConfig
from backend.app.modules.ai.schemas import (
    CivicInsightsResponse,
    CivicQAResponse,
    CivicQASource,
    FieldExtractionConfidence,
    GrievancePrefillSchema,
    NoticeExtractionResultSchema,
    TrendingTopic,
)

T = TypeVar("T", bound=BaseModel)


class FakeProvider:
    """Mock implementation of AIProvider returning deterministic responses
    without network calls or external API keys.
    """

    def __init__(self, should_fail: bool = False, custom_responses: Optional[Dict[str, Any]] = None):
        self.should_fail = should_fail
        self.custom_responses = custom_responses or {}
        self.call_history: List[Dict[str, Any]] = []

    async def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> str:
        self.call_history.append({
            "method": "generate_text",
            "prompt": prompt,
            "system_instruction": system_instruction,
            "config": config,
        })
        if self.should_fail:
            raise RuntimeError("FakeProvider configured to fail")
        
        if "generate_text" in self.custom_responses:
            return self.custom_responses["generate_text"]
        
        return "यस वडा कार्यालयको सूचना अनुसार सेवाग्राहीहरूले अनलाइन प्रणालीमार्फत सेवा लिन सक्नुहुनेछ।"

    async def generate_structured(
        self,
        prompt: str,
        response_schema: Type[T],
        system_instruction: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> T:
        self.call_history.append({
            "method": "generate_structured",
            "prompt": prompt,
            "schema": response_schema.__name__,
            "system_instruction": system_instruction,
            "config": config,
        })
        if self.should_fail:
            raise RuntimeError("FakeProvider configured to fail")

        if response_schema.__name__ in self.custom_responses:
            data = self.custom_responses[response_schema.__name__]
            return response_schema.model_validate(data)

        # Default fallbacks by known schema
        if response_schema == CivicQAResponse:
            return response_schema(
                answer="वडा नं. ४ को कार्यालय बिहान १० बजे देखि साँझ ५ बजे सम्म खुल्छ। नागरिकता सिफारिसका लागि वडा सचिवसँग सम्पर्क गर्नुहोस्।",
                confidence=0.98,
                sources=[
                    CivicQASource(id="notice-123", title="Ward Office Hours", source_type="citizen_charter")
                ],
                suggested_followups=["नागरिकता सिफारिसको दस्तुर कति हो?", "अनलाइन फारम कहाँ भर्ने?"],
            )

        if response_schema == CivicInsightsResponse:
            return response_schema(
                ward_number=4,
                time_window_days=7,
                executive_summary="यस हप्ता खानेपानी तथा सडक मर्मत सम्बन्धी गुनासोहरू बढेका छन्।",
                trending_topics=[
                    TrendingTopic(topic="खानेपानी आपूर्ति", mentions_count=42, sentiment="negative", category="water"),
                    TrendingTopic(topic="सडक बत्ती", mentions_count=18, sentiment="neutral", category="electricity"),
                ],
                top_grievance_categories=["खानेपानी", "सडक", "फोहोरमैला व्यवस्थापन"],
                recommended_ward_actions=["खानेपानी वितरण तालिका सार्वजनिक गर्ने", "सडक बत्ती मर्मत टोली खटाउने"],
                generated_at="2026-12-12T00:00:00Z",
            )

        if response_schema == GrievancePrefillSchema:
            return response_schema(
                suggested_title="ढल निकास बन्द भएको सम्बन्धमा",
                suggested_category="sanitation",
                suggested_ward=4,
                department="वडा पूर्वाधार तथा वातावरण शाखा",
                severity="high",
                sanitized_description="मुख्य सडकमा ढल फुटेर आवतजावतमा बाधा परेको छ।",
                detected_pii=[],
                safety_advisory=None,
            )

        # Generic dummy model instantiation
        return response_schema.model_construct()

    async def extract_document_data(
        self,
        file_bytes: bytes,
        mime_type: str,
        extraction_schema: Type[T],
        instructions: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> T:
        self.call_history.append({
            "method": "extract_document_data",
            "bytes_length": len(file_bytes),
            "mime_type": mime_type,
            "schema": extraction_schema.__name__,
            "instructions": instructions,
            "config": config,
        })
        if self.should_fail:
            raise RuntimeError("FakeProvider configured to fail")

        if extraction_schema.__name__ in self.custom_responses:
            data = self.custom_responses[extraction_schema.__name__]
            return extraction_schema.model_validate(data)

        if extraction_schema.__name__ == "GeminiVisionOCRSchema":
            return extraction_schema(
                pages=[
                    {
                        "page_number": 1,
                        "extracted_text": "श्री काठमाडौँ महानगरपालिका वडा नं. ४ कार्यालयको सूचना",
                        "estimated_confidence": 0.95,
                    }
                ],
                full_document_text="श्री काठमाडौँ महानगरपालिका वडा नं. ४ कार्यालयको सूचना",
                primary_language="ne",
                overall_confidence=0.95,
                warnings=[],
            )

        if extraction_schema == NoticeExtractionResultSchema:
            return extraction_schema(
                title_nepali=FieldExtractionConfidence(value="आकस्मिक वडा भेला सम्बन्धी सूचना", confidence=0.98),
                title_english=FieldExtractionConfidence(value="Urgent Ward Assembly Notice", confidence=0.95),
                ward_number=FieldExtractionConfidence(value=4, confidence=1.0),
                issuer=FieldExtractionConfidence(value="काठमाडौँ महानगरपालिका वडा नं. ४ कार्यालय", confidence=0.99),
                published_date_bs=FieldExtractionConfidence(value="२०८३-०८-२५", confidence=0.97),
                published_date_ad=FieldExtractionConfidence(value="2026-12-10", confidence=0.95),
                category=FieldExtractionConfidence(value="public_hearing", confidence=0.92),
                priority=FieldExtractionConfidence(value="high", confidence=0.90),
                summary_nepali=FieldExtractionConfidence(
                    value="आगामी आर्थिक वर्षको योजना तर्जुमाका लागि सम्पूर्ण वडाबासीलाई भेलामा उपस्थित हुन अनुरोध छ।",
                    confidence=0.96
                ),
                summary_english=FieldExtractionConfidence(
                    value="All residents are requested to attend the upcoming planning assembly for the next fiscal year.",
                    confidence=0.94
                ),
                action_deadline_bs=FieldExtractionConfidence(value="२०८३-०९-०१", confidence=0.88),
                action_required=FieldExtractionConfidence(value=True, confidence=0.99),
                eligible_wards=[4],
                raw_ocr_text="श्री काठमाडौँ महानगरपालिका वडा नं. ४ कार्यालय\nमिति: २०८३-०८-२५\nआकस्मिक वडा भेला सम्बन्धी सूचना...",
                overall_confidence=0.96,
                extraction_warnings=[],
            )

        return extraction_schema.model_construct()
