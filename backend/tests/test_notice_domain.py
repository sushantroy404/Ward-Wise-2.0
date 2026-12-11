import io
import pytest
from datetime import date
import nepali_datetime
import pypdf

from backend.app.modules.ai.fake_provider import FakeProvider
from backend.app.modules.notices import (
    FakeEngine,
    GeminiVisionEngine,
    NoticeExtractionResult,
    NoticeMetadata,
    NoticePostProcessingService,
    NoticeStatus,
    OCREngine,
    StructuredNoticeFields,
    TesseractEngine,
    ad_to_bs,
    bs_to_ad,
    can_transition,
    detect_script,
    latin_to_nepali_digits,
    nepali_to_latin_digits,
    normalize_date_pair,
    normalize_devanagari_text,
    parse_ad_date,
    parse_bs_date,
    validate_notice_transition,
)


# ==============================================================================
# 1. State Machine Tests
# ==============================================================================

def test_notice_status_valid_transitions():
    """Verify standard happy-path progression through the state machine."""
    # uploaded -> processing
    assert can_transition(NoticeStatus.UPLOADED, NoticeStatus.PROCESSING)
    validate_notice_transition(NoticeStatus.UPLOADED, NoticeStatus.PROCESSING)

    # processing -> extracted
    assert can_transition(NoticeStatus.PROCESSING, NoticeStatus.EXTRACTED)

    # extracted -> drafted
    assert can_transition(NoticeStatus.EXTRACTED, NoticeStatus.DRAFTED)

    # drafted -> in_review
    assert can_transition(NoticeStatus.DRAFTED, NoticeStatus.IN_REVIEW)

    # in_review -> approved
    assert can_transition(NoticeStatus.IN_REVIEW, NoticeStatus.APPROVED)

    # in_review -> rejected
    assert can_transition(NoticeStatus.IN_REVIEW, NoticeStatus.REJECTED)

    # rejected -> drafted
    assert can_transition(NoticeStatus.REJECTED, NoticeStatus.DRAFTED)

    # approved -> published
    assert can_transition(NoticeStatus.APPROVED, NoticeStatus.PUBLISHED)

    # published -> archived
    assert can_transition(NoticeStatus.PUBLISHED, NoticeStatus.ARCHIVED)


def test_notice_status_invalid_transitions():
    """Verify illegal transitions raise ValueError and are blocked."""
    # Cannot jump from uploaded directly to published
    assert not can_transition(NoticeStatus.UPLOADED, NoticeStatus.PUBLISHED)
    with pytest.raises(ValueError, match="Invalid NoticeStatus transition"):
        validate_notice_transition(NoticeStatus.UPLOADED, NoticeStatus.PUBLISHED)

    # Cannot jump from extracted to published without review and approval
    assert not can_transition(NoticeStatus.EXTRACTED, NoticeStatus.PUBLISHED)
    with pytest.raises(ValueError, match="Invalid NoticeStatus transition"):
        validate_notice_transition(NoticeStatus.EXTRACTED, NoticeStatus.PUBLISHED)

    # Archived is a terminal state
    assert not can_transition(NoticeStatus.ARCHIVED, NoticeStatus.DRAFTED)
    with pytest.raises(ValueError, match="Invalid NoticeStatus transition"):
        validate_notice_transition(NoticeStatus.ARCHIVED, NoticeStatus.DRAFTED)


# ==============================================================================
# 2. Date Parsing & Conversion Tests
# ==============================================================================

def test_parse_bs_date_formats():
    """Verify parsing various synthetic Nepali BS date formats."""
    # Numeric with Latin digits
    d1 = parse_bs_date("2081-01-15")
    assert d1 == nepali_datetime.date(2081, 1, 15)

    # Numeric with Devanagari numerals
    d2 = parse_bs_date("२०८१-०१-१५")
    assert d2 == nepali_datetime.date(2081, 1, 15)

    # Slash delimiter
    d3 = parse_bs_date("२०८१/०२/१०")
    assert d3 == nepali_datetime.date(2081, 2, 10)

    # Named Nepali month format
    d4 = parse_bs_date("२०८१ वैशाख १५")
    assert d4 == nepali_datetime.date(2081, 1, 15)

    # Invalid BS date
    assert parse_bs_date("not-a-date") is None
    assert parse_bs_date("2081-13-45") is None


def test_bs_ad_bidirectional_conversion():
    """Verify BS <-> AD conversions using nepali_datetime."""
    # 2081-01-15 BS corresponds to 2024-04-27 AD
    bs = nepali_datetime.date(2081, 1, 15)
    ad = bs_to_ad(bs)
    assert ad == date(2024, 4, 27)

    # Backwards from AD to BS
    bs_derived = ad_to_bs(ad)
    assert bs_derived == bs


def test_normalize_date_pair():
    """Verify date pair normalization, harmonization and divergence warnings."""
    # Harmonize when only BS is given
    bs_str, ad_val, warn = normalize_date_pair(date_bs_str="२०८१-०१-१५")
    assert bs_str == "2081-01-15"
    assert ad_val == date(2024, 4, 27)
    assert warn is None

    # Harmonize when only AD is given
    bs_str2, ad_val2, warn2 = normalize_date_pair(date_ad_val=date(2024, 4, 27))
    assert bs_str2 == "2081-01-15"
    assert ad_val2 == date(2024, 4, 27)
    assert warn2 is None

    # Warning on discordant dates
    _, _, mismatch_warn = normalize_date_pair(date_bs_str="2081-01-15", date_ad_val=date(2024, 1, 1))
    assert mismatch_warn is not None
    assert "resolves to AD" in mismatch_warn


# ==============================================================================
# 3. Devanagari & Numeral Normalization Tests
# ==============================================================================

def test_numeral_conversion():
    """Verify bidirectional digit conversion between Nepali and Latin digits."""
    nepali_digits = "०१२३४५६७८९"
    latin_digits = "0123456789"

    assert nepali_to_latin_digits(nepali_digits) == latin_digits
    assert latin_to_nepali_digits(latin_digits) == nepali_digits

    mixed = "वडा नं. ४, फोन: ०१-४४१२३४५, कोड: A-123"
    assert nepali_to_latin_digits(mixed) == "वडा नं. 4, फोन: 01-4412345, कोड: A-123"


def test_devanagari_text_normalization():
    """Verify unicode NFC normalization, whitespace, and danda cleanup."""
    raw = "काठमाडौं   महानगरपालिका | वडा  नं   ४ ।।।"
    norm = normalize_devanagari_text(raw)
    assert "काठमाडौं महानगरपालिका" in norm
    assert "।" in norm
    assert "|" not in norm


def test_script_detection():
    """Verify script detection and mixed-script ratio."""
    nepali_text = "काठमाडौं महानगरपालिका वडा नं. ४ को कार्यालय"
    s1, r1 = detect_script(nepali_text)
    assert s1 == "devanagari"
    assert r1 >= 0.85

    english_text = "Kathmandu Metropolitan City Ward Office No. 4"
    s2, r2 = detect_script(english_text)
    assert s2 == "latin"
    assert r2 <= 0.15

    mixed_text = "Ward No. 4 वडा कार्यालय, Baluwatar बालुवाटार"
    s3, r3 = detect_script(mixed_text)
    assert s3 == "mixed"
    assert 0.15 < r3 < 0.85


# ==============================================================================
# 4. OCR Engines Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_fake_ocr_engine_protocol():
    """Verify FakeEngine conforms to OCREngine Protocol."""
    engine: OCREngine = FakeEngine()
    result = await engine.extract(b"dummy bytes", mime="application/pdf")
    assert result.engine_name == "FakeEngine"
    assert result.overall_confidence == 0.95
    assert len(result.pages) == 1
    assert "काठमाडौं महानगरपालिका" in result.raw_text


@pytest.mark.asyncio
async def test_tesseract_engine_pdf_text_layer():
    """Verify TesseractEngine extracts native text layer from synthetic PDF."""
    # Construct a synthetic in-memory PDF using pypdf
    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=200, height=200)
    pdf_bytes_io = io.BytesIO()
    writer.write(pdf_bytes_io)
    pdf_bytes = pdf_bytes_io.getvalue()

    engine = TesseractEngine()
    result = await engine.extract(pdf_bytes, mime="application/pdf")
    assert result.engine_name == "TesseractEngine"
    assert result.pages_count == 1


@pytest.mark.asyncio
async def test_gemini_vision_engine_through_single_provider():
    """Verify GeminiVisionEngine delegates to AIProvider and returns structured OCR."""
    provider = FakeProvider()
    engine = GeminiVisionEngine(provider=provider)

    result = await engine.extract(b"mock pdf bytes", mime="application/pdf")
    assert result.engine_name == "GeminiVisionEngine"
    assert result.overall_confidence > 0.0


# ==============================================================================
# 5. Extraction Post-Processing, Warnings, & Human Review Staging
# ==============================================================================

@pytest.mark.asyncio
async def test_post_processing_low_confidence_and_duplicate_warnings():
    """Verify warnings for low confidence fields and possible duplicate documents."""
    canned_structured = {
        "title_ne": "खानेपानी सम्बन्धी सूचना",
        "title_en": "Drinking Water Notice",
        "issuing_authority": "Ward Office",
        "reference_number": "४५२/०८१",
        "ward_number": 4,
        "municipality": "Kathmandu",
        "category": "water",
        "notice_date_bs": "2081-01-15",
        "confidence_ratings": {
            "title_ne": 0.95,
            "issuing_authority": 0.50,  # Low confidence triggers warning
            "reference_number": 0.90,
        },
    }

    provider = FakeProvider(custom_responses={"StructuredNoticeFields": canned_structured})
    service = NoticePostProcessingService(ai_provider=provider)

    ocr_res = await FakeEngine().extract(b"mock bytes", mime="application/pdf")
    sample_doc_bytes = b"document unique content A"

    # First extraction
    extraction1 = await service.post_process_extraction(ocr_res, document_bytes=sample_doc_bytes)
    assert extraction1.title_ne.value == "खानेपानी सम्बन्धी सूचना"
    assert extraction1.issuing_authority.warning is not None
    assert "Low confidence" in extraction1.issuing_authority.warning

    # Second extraction with SAME bytes triggers duplicate warning
    extraction2 = await service.post_process_extraction(ocr_res, document_bytes=sample_doc_bytes)
    assert any("Possible duplicate document" in w for w in extraction2.warnings)

    # Creating draft from extraction MUST NOT auto-publish
    draft = service.create_draft_from_extraction(extraction1)
    assert isinstance(draft, NoticeMetadata)
    assert draft.title_ne == "खानेपानी सम्बन्धी सूचना"

    # Attempting to create a draft directly with PUBLISHED status is forbidden
    with pytest.raises(ValueError, match="cannot be initialized to 'published'"):
        service.create_draft_from_extraction(extraction1, status=NoticeStatus.PUBLISHED)


def test_file_size_validation():
    """Verify oversize document rejection."""
    service = NoticePostProcessingService(ai_provider=FakeProvider())
    oversize = b"0" * (26 * 1024 * 1024)  # 26 MB (Limit is 25 MB)
    with pytest.raises(ValueError, match="exceeds maximum permitted limit"):
        service.validate_file_size(oversize)
