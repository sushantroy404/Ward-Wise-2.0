"""Phase 6 Tests: OCR Execution against Storage and Job Interfaces (Person 3)."""

import io
import uuid
from types import SimpleNamespace
import pytest

from backend.app.modules.notices.jobs import (
    NoticeOCRError,
    NoticeOCRJobHandler,
    notice_document_auth_check,
    register_notice_jobs_and_policies,
)
from backend.app.modules.notices.ocr_engine import OCRDocumentResult, OCREngine, OCRPageResult
from backend.app.services.job_queue import InlineJobQueue, JobHandlerRegistry, JobStatus
from backend.app.services.storage_service import InMemoryStorage


class FakeDocRepo:
    def __init__(self) -> None:
        self.docs = {}
        self.extractions = {}

    async def get_document(self, doc_id: str):
        return self.docs.get(doc_id)

    async def get_extraction(self, doc_id: str, version: int):
        return self.extractions.get((doc_id, version))

    async def save_extraction(self, notice_document_id: str, version: int, output: OCRDocumentResult):
        rec = {
            "id": str(uuid.uuid4()),
            "notice_document_id": notice_document_id,
            "version": version,
            "raw_text": output.raw_text,
            "confidence": output.overall_confidence,
        }
        self.extractions[(notice_document_id, version)] = rec
        return rec

    async def update_document_status(self, doc_id: str, status: str, error: str = None):
        if doc_id in self.docs:
            self.docs[doc_id]["status"] = status
            self.docs[doc_id]["error"] = error


class FakeOCREngine(OCREngine):
    def __init__(self, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.calls = 0

    @property
    def engine_name(self) -> str:
        return "fake_ocr"

    async def extract(self, file_bytes: bytes, content_type: str, language_hint: str = "ne+en") -> OCRDocumentResult:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("Transient OCR engine failure")
        return OCRDocumentResult(
            pages=[OCRPageResult(page_number=1, text="Ward 4 Water Supply Notice", confidence=0.95)],
            raw_text="Ward 4 Water Supply Notice",
            overall_confidence=0.95,
            engine_name=self.engine_name,
            pages_count=1,
        )


@pytest.mark.asyncio
async def test_ocr_job_success_and_duplicate_idempotency():
    storage = InMemoryStorage()
    repo = FakeDocRepo()
    engine = FakeOCREngine()

    pdf_bytes = b"%PDF-1.4\n1 0 obj << /Type /Page >> endobj\n"
    obj = await storage.put(io.BytesIO(pdf_bytes), "notice.pdf", "application/pdf", owner_id="u1", purpose="notice_document")
    doc_id = str(uuid.uuid4())
    repo.docs[doc_id] = {"id": doc_id, "storage_key": obj.key, "content_type": "application/pdf", "status": "pending"}

    handler = NoticeOCRJobHandler(storage, engine, repo)
    reg = JobHandlerRegistry()
    reg.register("notice.process_document", handler.handle)
    q = InlineJobQueue(registry=reg)

    j1 = await q.enqueue("notice.process_document", {"notice_document_id": doc_id, "version": 1}, idempotency_key="ocr-1")
    assert (await q.status(j1)).status == JobStatus.COMPLETED
    assert repo.docs[doc_id]["status"] == "extracted"
    assert engine.calls == 1

    # Duplicate job -> single extraction result
    j2 = await q.enqueue("notice.process_document", {"notice_document_id": doc_id, "version": 1}, idempotency_key="ocr-1")
    assert j1 == j2
    assert len(repo.extractions) == 1

    # Direct handler call with same (doc_id, version) also idempotent
    res2 = await handler.handle({"notice_document_id": doc_id, "version": 1})
    assert res2["status"] == "already_extracted"
    assert engine.calls == 1


@pytest.mark.asyncio
async def test_ocr_job_corrupt_encrypted_and_huge_page_count():
    storage = InMemoryStorage()
    repo = FakeDocRepo()
    engine = FakeOCREngine()
    handler = NoticeOCRJobHandler(storage, engine, repo, max_pages=2)

    # 1. Password-protected PDF
    enc_pdf = b"%PDF-1.4\n/Encrypt << >>\n"
    obj_enc = await storage.put(io.BytesIO(enc_pdf), "enc.pdf", "application/pdf", owner_id="u1", purpose="notice_document")
    d_enc = str(uuid.uuid4())
    repo.docs[d_enc] = {"id": d_enc, "storage_key": obj_enc.key, "content_type": "application/pdf", "status": "pending"}
    with pytest.raises(NoticeOCRError, match="Password-protected"):
        await handler.handle({"notice_document_id": d_enc})
    assert repo.docs[d_enc]["status"] == "failed"

    # 2. Huge page count (> 2)
    huge_pdf = b"%PDF-1.4\n" + (b"/Type /Page\n" * 5)
    obj_huge = await storage.put(io.BytesIO(huge_pdf), "huge.pdf", "application/pdf", owner_id="u1", purpose="notice_document")
    d_huge = str(uuid.uuid4())
    repo.docs[d_huge] = {"id": d_huge, "storage_key": obj_huge.key, "content_type": "application/pdf", "status": "pending"}
    with pytest.raises(NoticeOCRError, match="exceeds cap"):
        await handler.handle({"notice_document_id": d_huge})

    # 3. Corrupt / empty file
    d_empty = str(uuid.uuid4())
    storage._blobs["notice_document/empty.pdf"] = (b"", "application/pdf")
    repo.docs[d_empty] = {"id": d_empty, "storage_key": "notice_document/empty.pdf", "content_type": "application/pdf", "status": "pending"}
    with pytest.raises(NoticeOCRError, match="Corrupt or empty"):
        await handler.handle({"notice_document_id": d_empty})


@pytest.mark.asyncio
async def test_ocr_engine_failure_retry_and_storage_policy():
    storage = InMemoryStorage()
    repo = FakeDocRepo()
    engine = FakeOCREngine(fail_times=1)
    handler = NoticeOCRJobHandler(storage, engine, repo)

    pdf_bytes = b"%PDF-1.4\n1 0 obj << /Type /Page >> endobj\n"
    obj = await storage.put(io.BytesIO(pdf_bytes), "notice.pdf", "application/pdf", owner_id="u1", purpose="notice_document")
    doc_id = str(uuid.uuid4())
    repo.docs[doc_id] = {"id": doc_id, "storage_key": obj.key, "content_type": "application/pdf", "status": "pending"}

    # First attempt fails
    with pytest.raises(RuntimeError, match="Transient"):
        await handler.handle({"notice_document_id": doc_id, "version": 1})

    # Retry succeeds
    res = await handler.handle({"notice_document_id": doc_id, "version": 1})
    assert res["status"] == "extracted"
    assert repo.docs[doc_id]["status"] == "extracted"

    # Storage policy auth check
    register_notice_jobs_and_policies(handler.handle)
    editor = SimpleNamespace(role="citizen", permissions={"notice_editor"})
    citizen = SimpleNamespace(role="citizen", permissions=set())
    assert await notice_document_auth_check(editor) is True
    assert await notice_document_auth_check(citizen) is False
