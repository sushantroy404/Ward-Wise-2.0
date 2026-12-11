import pytest
from datetime import datetime, timezone
from backend.app.modules.ai.protocols import AIProvider, ModelConfig
from backend.app.modules.ai.fake_provider import FakeProvider
from backend.app.modules.ai.schemas import (
    CivicInsightsResponse,
    CivicQARequest,
    CivicQAResponse,
    DocumentExtractionRequest,
    FieldExtractionConfidence,
    GrievancePrefillSchema,
    NoticeExtractionResultSchema,
)
from backend.app.modules.notices.models import (
    ExtractionResult,
    GovernmentNotice,
    HelloSarkarGrievance,
    NoticeDocument,
    NoticeDraft,
    PublicationRecord,
    ReviewDecision,
)
from backend.app.modules.notices.schemas import (
    GovernmentNoticeCreate,
    GovernmentNoticeResponse,
    GrievanceCreateRequest,
    GrievanceResponse,
    NoticeReviewRequest,
)


def test_fake_provider_satisfies_ai_provider_protocol():
    """Verify that FakeProvider adheres strictly to AIProvider Protocol runtime check."""
    provider = FakeProvider()
    assert isinstance(provider, AIProvider)


@pytest.mark.asyncio
async def test_fake_provider_generate_text():
    """Test text generation on FakeProvider."""
    provider = FakeProvider()
    res = await provider.generate_text("वडा कार्यालयको सम्पर्क नम्बर के हो?")
    assert isinstance(res, str)
    assert len(res) > 0
    assert len(provider.call_history) == 1
    assert provider.call_history[0]["method"] == "generate_text"


@pytest.mark.asyncio
async def test_fake_provider_generate_structured_civic_qa():
    """Test structured generation returning CivicQAResponse."""
    provider = FakeProvider()
    res = await provider.generate_structured(
        prompt="वडा नं ४ मा खानेपानी कहिले आउँछ?",
        response_schema=CivicQAResponse,
    )
    assert isinstance(res, CivicQAResponse)
    assert "१० बजे" in res.answer or len(res.answer) > 0
    assert res.confidence > 0.0
    assert len(res.sources) >= 1


@pytest.mark.asyncio
async def test_fake_provider_extract_document_data():
    """Test multimodal document extraction using FakeProvider."""
    provider = FakeProvider()
    dummy_pdf_bytes = b"%PDF-1.4 mock pdf content for testing"
    res = await provider.extract_document_data(
        file_bytes=dummy_pdf_bytes,
        mime_type="application/pdf",
        extraction_schema=NoticeExtractionResultSchema,
    )
    assert isinstance(res, NoticeExtractionResultSchema)
    assert res.title_nepali.value is not None
    assert res.ward_number.value == 4
    assert res.overall_confidence > 0.90
    assert 4 in res.eligible_wards


def test_unregistered_orm_models_instantiation():
    """Verify that unregistered domain models can be instantiated without DB/registry conflict."""
    doc = NoticeDocument(
        filename="ward4_notice_2083.pdf",
        storage_path="uploads/notices/ward4_notice_2083.pdf",
        mime_type="application/pdf",
        file_size_bytes=1048576,
        checksum_sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        uploaded_by_user_id="user-admin-1",
    )
    assert doc.filename == "ward4_notice_2083.pdf"
    assert doc.checksum_sha256.startswith("e3b0")

    notice = GovernmentNotice(
        title_nepali="सार्वजनिक सुनुवाइ सम्बन्धी सूचना",
        title_english="Notice regarding Public Hearing",
        category="public_hearing",
        ward_number=4,
        issuer="Ward 4 Office",
        published_by_user_id="user-admin-1",
        status="published",
    )
    assert notice.title_nepali == "सार्वजनिक सुनुवाइ सम्बन्धी सूचना"
    assert notice.ward_number == 4
    assert notice.status == "published"

    grievance = HelloSarkarGrievance(
        citizen_user_id="citizen-123",
        title="सडक मर्मत ढिलाइ",
        description="गल्ली नं २ को मुख्य बाटो ३ महिनादेखि खनेर अलपत्र पारिएको छ।",
        category="infrastructure",
        ward_number=4,
        severity="high",
        status="submitted",
    )
    assert grievance.title == "सडक मर्मत ढिलाइ"
    assert grievance.status == "submitted"


def test_notice_pydantic_schemas_validation():
    """Verify notice schemas validation."""
    create_payload = {
        "title_nepali": "स्वास्थ्य शिविर संचालन सम्बन्धी",
        "title_english": "Health Camp Notice",
        "category": "health",
        "ward_number": 4,
        "issuer": "Ward 4 Health Post",
        "priority": "normal",
    }
    schema = GovernmentNoticeCreate(**create_payload)
    assert schema.title_nepali == "स्वास्थ्य शिविर संचालन सम्बन्धी"
    assert schema.ward_number == 4

    response_payload = {
        **create_payload,
        "id": "notice-uuid-1",
        "status": "published",
        "published_by_user_id": "user-uuid-1",
        "published_at": datetime.now(timezone.utc),
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    resp = GovernmentNoticeResponse(**response_payload)
    assert resp.id == "notice-uuid-1"
    assert resp.status == "published"
