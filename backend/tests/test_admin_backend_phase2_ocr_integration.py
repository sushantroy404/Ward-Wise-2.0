"""Phase 2 End-to-End OCR & JobQueue Integration Tests.

Validates the complete notice OCR pipeline using:
- Real SQLAlchemy NoticeDocument, ExtractionResult, NoticeAuditEvent models.
- Real StorageService with LocalStorageBackend.
- Persistent JobQueue and JobWorker.
- Worker registration via register_notice_jobs_and_policies.
- GeminiVisionEngine with controlled deterministic FakeProvider.
- Failure, retry, and reprocessing idempotency.
"""

import io
import uuid
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.job_record import JobRecord, JobStatus
from backend.app.models.user import User, UserRole
from backend.app.modules.ai.fake_provider import FakeProvider
from backend.app.modules.ai.gemini_adapter import GeminiAdapter
from backend.app.modules.notices.gemini_vision_engine import GeminiVisionEngine
from backend.app.modules.notices.jobs import (
    NoticeOCRJobHandler,
    default_notice_process_document_handler,
    register_notice_jobs_and_policies,
)
from backend.app.modules.notices.models import (
    ExtractionResult,
    GovernmentNotice,
    NoticeAuditEvent,
    NoticeDocument,
)
from backend.app.modules.notices.repositories import SQLAlchemyNoticeDocumentRepository
from backend.app.services.job_queue import JobQueue, JobWorker, job_handler_registry
from backend.app.services.storage_service import LocalStorageBackend, StorageService

VALID_PDF_BYTES = b"%PDF-1.4\n1 0 obj << /Type /Page >> endobj\n2 0 obj << /Type /Catalog >> endobj\ntrailer << >>\n%%EOF"


async def _make_official(db: AsyncSession) -> User:
    u = User(
        id=str(uuid.uuid4()),
        email=f"official_{uuid.uuid4().hex[:6]}@example.com",
        username=f"off_{uuid.uuid4().hex[:6]}",
        hashed_password="hash",
        full_name="Ward Official",
        role=UserRole.WARD_OFFICIAL,
        is_active=True,
    )
    db.add(u)
    await db.flush()
    return u


@pytest.mark.asyncio
async def test_worker_handler_registration_and_executability():
    """Verify register_notice_jobs_and_policies registers notice.process_document handler."""
    register_notice_jobs_and_policies()
    handler = job_handler_registry.get("notice.process_document")
    assert handler is not None
    assert callable(handler)

    worker = JobWorker(session_factory=None, registry=job_handler_registry)
    health = worker.health_check()
    assert "notice.process_document" in health["registered_handlers"]


@pytest.mark.asyncio
async def test_e2e_notice_upload_queue_worker_claim_and_extraction_saved(
    tmp_path, db_session: AsyncSession
):
    """End-to-End: Upload document -> persistent JobQueue -> JobWorker claim -> OCR extraction -> DB persistence."""
    official = await _make_official(db_session)
    storage = StorageService(db=db_session, backend=LocalStorageBackend(str(tmp_path)))

    # 1. Upload Document via StorageService
    stored_obj = await storage.put(
        io.BytesIO(VALID_PDF_BYTES),
        filename="ward_assembly_notice.pdf",
        content_type="application/pdf",
        owner_id=official.id,
        purpose="notice_document",
        actor=official,
    )

    doc = NoticeDocument(
        id=str(uuid.uuid4()),
        filename="ward_assembly_notice.pdf",
        storage_path=stored_obj.key,
        mime_type="application/pdf",
        file_size_bytes=len(VALID_PDF_BYTES),
        checksum_sha256=stored_obj.sha256,
        uploaded_by_user_id=official.id,
    )
    db_session.add(doc)
    await db_session.flush()

    # 2. Queue OCR job on persistent JobQueue
    q = JobQueue(db_session)
    job_id = await q.enqueue(
        "notice.process_document",
        {"notice_document_id": doc.id, "version": 1},
        idempotency_key=f"ocr-{doc.id}-v1",
    )

    # 3. Setup worker with deterministic fake Gemini engine and real persistence
    fake_provider = FakeProvider(
        custom_responses={
            "GeminiVisionOCRSchema": {
                "pages": [
                    {
                        "page_number": 1,
                        "extracted_text": "काठमाडौँ महानगरपालिका वडा नं. ४ को सूचना\nआकस्मिक वडा भेला सम्बन्धी।",
                        "estimated_confidence": 0.98,
                    }
                ],
                "full_document_text": "काठमाडौँ महानगरपालिका वडा नं. ४ को सूचना\nआकस्मिक वडा भेला सम्बन्धी।",
                "primary_language": "ne",
                "overall_confidence": 0.98,
                "warnings": [],
            }
        }
    )
    engine = GeminiVisionEngine(provider=fake_provider)
    repo = SQLAlchemyNoticeDocumentRepository(db=db_session)
    handler = NoticeOCRJobHandler(storage_service=storage, ocr_engine=engine, document_repo=repo)

    # Register custom handler into local worker registry
    from backend.app.services.job_queue import JobHandlerRegistry

    reg = JobHandlerRegistry()
    reg.register("notice.process_document", handler.handle)

    # 4. Worker claims and executes job
    worker = JobWorker(session_factory=None, registry=reg)
    processed_count = await worker.run_once(db_session)
    assert processed_count == 1

    # 5. Verify Job Record completed
    job_info = await q.status(job_id)
    assert job_info is not None
    assert job_info.status == JobStatus.COMPLETED
    assert job_info.attempts == 1

    # 6. Verify ExtractionResult persisted in database
    res = await db_session.execute(
        select(ExtractionResult).where(ExtractionResult.document_id == doc.id)
    )
    extractions = res.scalars().all()
    assert len(extractions) == 1
    ext = extractions[0]
    assert "काठमाडौँ महानगरपालिका" in ext.raw_ocr_text
    assert ext.ai_provider == "GeminiVisionEngine"
    assert ext.confidence_scores.get("overall") == 0.98

    # 7. Verify Audit Event recorded
    audit_res = await db_session.execute(
        select(NoticeAuditEvent).where(NoticeAuditEvent.notice_id == doc.id)
    )
    audits = audit_res.scalars().all()
    assert any(a.to_status == "extracted" for a in audits)


@pytest.mark.asyncio
async def test_e2e_reprocessing_and_idempotency_no_duplicate_records(
    tmp_path, db_session: AsyncSession
):
    """Verify duplicate job runs do not duplicate records, and reprocessing creates version 2."""
    official = await _make_official(db_session)
    storage = StorageService(db=db_session, backend=LocalStorageBackend(str(tmp_path)))

    stored_obj = await storage.put(
        io.BytesIO(VALID_PDF_BYTES),
        filename="tax_notice.pdf",
        content_type="application/pdf",
        owner_id=official.id,
        purpose="notice_document",
        actor=official,
    )
    doc = NoticeDocument(
        id=str(uuid.uuid4()),
        filename="tax_notice.pdf",
        storage_path=stored_obj.key,
        mime_type="application/pdf",
        file_size_bytes=len(VALID_PDF_BYTES),
        checksum_sha256=stored_obj.sha256,
        uploaded_by_user_id=official.id,
    )
    db_session.add(doc)
    await db_session.flush()

    repo = SQLAlchemyNoticeDocumentRepository(db=db_session)
    engine = GeminiVisionEngine(provider=FakeProvider())
    handler = NoticeOCRJobHandler(storage_service=storage, ocr_engine=engine, document_repo=repo)

    # Initial extraction (version 1)
    res1 = await handler.handle({"notice_document_id": doc.id, "version": 1})
    assert res1["status"] == "extracted"

    # Duplicate execution of version 1 -> idempotent, returns existing without duplicate
    res_dup = await handler.handle({"notice_document_id": doc.id, "version": 1})
    assert res_dup["status"] == "already_extracted"
    assert res_dup["extraction_id"] == res1["extraction_id"]

    all_ext = (
        await db_session.execute(
            select(ExtractionResult).where(ExtractionResult.document_id == doc.id)
        )
    ).scalars().all()
    assert len(all_ext) == 1

    # Reprocess as version 2
    res2 = await handler.handle({"notice_document_id": doc.id, "version": 2})
    assert res2["status"] == "extracted"
    assert res2["version"] == 2
    assert res2["extraction_id"] != res1["extraction_id"]

    # Verify 2 extraction rows total (version 1 and version 2)
    all_ext_after = (
        await db_session.execute(
            select(ExtractionResult).where(ExtractionResult.document_id == doc.id)
        )
    ).scalars().all()
    assert len(all_ext_after) == 2


@pytest.mark.asyncio
async def test_e2e_processing_failure_recording_and_retry(tmp_path, db_session: AsyncSession):
    """Verify processing failure updates document status to 'failed' and worker records error."""
    official = await _make_official(db_session)
    storage = StorageService(db=db_session, backend=LocalStorageBackend(str(tmp_path)))

    stored_obj = await storage.put(
        io.BytesIO(VALID_PDF_BYTES),
        filename="failing_notice.pdf",
        content_type="application/pdf",
        owner_id=official.id,
        purpose="notice_document",
        actor=official,
    )
    doc = NoticeDocument(
        id=str(uuid.uuid4()),
        filename="failing_notice.pdf",
        storage_path=stored_obj.key,
        mime_type="application/pdf",
        file_size_bytes=len(VALID_PDF_BYTES),
        checksum_sha256=stored_obj.sha256,
        uploaded_by_user_id=official.id,
    )
    db_session.add(doc)
    await db_session.flush()

    q = JobQueue(db_session)
    job_id = await q.enqueue(
        "notice.process_document",
        {"notice_document_id": doc.id, "version": 1},
        max_attempts=2,
    )

    # Fake engine configured to fail
    failing_provider = FakeProvider(should_fail=True)
    engine = GeminiVisionEngine(provider=failing_provider)
    repo = SQLAlchemyNoticeDocumentRepository(db=db_session)
    handler = NoticeOCRJobHandler(storage_service=storage, ocr_engine=engine, document_repo=repo)

    from backend.app.services.job_queue import JobHandlerRegistry

    reg = JobHandlerRegistry()
    reg.register("notice.process_document", handler.handle)

    worker = JobWorker(session_factory=None, registry=reg)

    # First attempt: fails, increments attempts, updates status
    await worker.run_once(db_session)
    status1 = await q.status(job_id)
    assert status1.status == JobStatus.FAILED
    assert status1.attempts == 1
    assert "FakeProvider configured to fail" in (status1.last_error or "")

    # Document audit trail records "failed" status
    audits = (
        await db_session.execute(
            select(NoticeAuditEvent).where(NoticeAuditEvent.notice_id == doc.id)
        )
    ).scalars().all()
    assert any(a.to_status == "failed" for a in audits)

    # Reset run_at to allow immediate retry
    job_row = (await db_session.execute(select(JobRecord).where(JobRecord.id == job_id))).scalar_one()
    from datetime import datetime, timezone
    job_row.run_at = datetime.now(timezone.utc)
    await db_session.flush()

    # Second attempt: reaches max_attempts -> dead letter
    await worker.run_once(db_session)
    status2 = await q.status(job_id)
    assert status2.status == JobStatus.DEAD_LETTER
    assert status2.attempts == 2


def test_gemini_adapter_interface_and_fake_distinction():
    """Verify GeminiVisionEngine wraps both FakeProvider and GeminiAdapter cleanly."""
    fake_prov = FakeProvider()
    fake_engine = GeminiVisionEngine(provider=fake_prov)
    assert fake_engine.provider == fake_prov

    # Production GeminiAdapter requires GEMINI_API_KEY when calling API
    prod_adapter = GeminiAdapter(api_key="test_key_dummy")
    assert prod_adapter.api_key == "test_key_dummy"
    prod_engine = GeminiVisionEngine(provider=prod_adapter)
    assert prod_engine.provider == prod_adapter
