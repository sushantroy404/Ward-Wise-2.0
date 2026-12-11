"""Phase 7 Integration Test: Notice PDF Upload -> OCR Job -> Extraction -> Status 'extracted'."""

import io
import uuid
from types import SimpleNamespace
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.api import api_router
from backend.app.core.exceptions import ForbiddenException
from backend.app.models.job_record import JobStatus
from backend.app.models.user import User, UserRole
from backend.app.modules.notices.jobs import (
    NoticeOCRJobHandler,
    register_notice_jobs_and_policies,
)
from backend.app.modules.notices.ocr_engine import OCRDocumentResult, OCREngine, OCRPageResult
from backend.app.services.job_queue import JobHandlerRegistry, JobQueue, JobWorker
from backend.app.services.storage_service import LocalStorageBackend, StorageService

PDF_BYTES = b"%PDF-1.4\n1 0 obj << /Type /Page >> endobj\n"


class _FakeDocRepo:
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
        }
        self.extractions[(notice_document_id, version)] = rec
        return rec

    async def update_document_status(self, doc_id: str, status: str, error: str = None):
        if doc_id in self.docs:
            self.docs[doc_id]["status"] = status


class _FakeOCREngine(OCREngine):
    @property
    def engine_name(self) -> str:
        return "fake_tesseract"

    async def extract(self, file_bytes: bytes, content_type: str, language_hint: str = "ne+en") -> OCRDocumentResult:
        return OCRDocumentResult(
            pages=[OCRPageResult(page_number=1, text="Official Ward 4 Notice", confidence=0.92)],
            raw_text="Official Ward 4 Notice",
            overall_confidence=0.92,
            engine_name=self.engine_name,
            pages_count=1,
        )


@pytest.mark.asyncio
async def test_notice_router_registered():
    from backend.app.api.v1.api import register_routers
    from backend.app.modules.notices import api as notices

    r = register_routers()
    assert notices.router is not None
    assert len(r.routes) > 0


@pytest.mark.asyncio
async def test_notice_upload_job_extraction_and_auth(tmp_path, db_session: AsyncSession):
    register_notice_jobs_and_policies()

    storage = StorageService(db=db_session, backend=LocalStorageBackend(str(tmp_path)))
    citizen = SimpleNamespace(id=str(uuid.uuid4()), role="citizen", permissions=set())
    editor = SimpleNamespace(id=str(uuid.uuid4()), role="citizen", permissions={"notice_editor"})

    # Unauthorized citizen rejected
    with pytest.raises(ForbiddenException):
        await storage.put(
            io.BytesIO(PDF_BYTES),
            filename="notice.pdf",
            content_type="application/pdf",
            owner_id=citizen.id,
            purpose="notice_document",
            actor=citizen,
        )

    # Authorized notice_editor uploads PDF
    obj = await storage.put(
        io.BytesIO(PDF_BYTES),
        filename="notice.pdf",
        content_type="application/pdf",
        owner_id=editor.id,
        purpose="notice_document",
        actor=editor,
    )

    repo = _FakeDocRepo()
    doc_id = str(uuid.uuid4())
    repo.docs[doc_id] = {"id": doc_id, "storage_key": obj.key, "content_type": "application/pdf", "status": "pending"}

    handler = NoticeOCRJobHandler(storage, _FakeOCREngine(), repo)
    reg = JobHandlerRegistry()
    reg.register("notice.process_document", handler.handle)

    q = JobQueue(db_session)
    job_id = await q.enqueue("notice.process_document", {"notice_document_id": doc_id, "version": 1})

    worker = JobWorker(session_factory=None, registry=reg)
    await worker.run_once(db_session)

    assert (await q.status(job_id)).status == JobStatus.COMPLETED
    assert repo.docs[doc_id]["status"] == "extracted"
    assert (doc_id, 1) in repo.extractions
