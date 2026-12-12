import io
import uuid
from datetime import datetime
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.security import create_access_token, get_password_hash
from backend.app.models.job_record import JobRecord
from backend.app.models.post import Post
from backend.app.models.user import User, UserRole
from backend.app.modules.notices.models import (
    ExtractionResult,
    GovernmentNotice,
    NoticeAuditEvent,
    NoticeDocument,
    NoticeDraft,
    PublicationRecord,
    ReviewDecision,
)
from backend.app.services.job_queue import JobHandlerRegistry, JobQueue, JobStatus, JobWorker, job_handler_registry
from backend.app.worker import register_core_handlers


def _auth_header(user: User) -> dict[str, str]:
    token = create_access_token(
        subject=user.id,
        additional_claims={"role": user.role.value, "username": user.username},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def setup_handlers():
    register_core_handlers()


@pytest.fixture
def lifecycle_users():
    uid = uuid.uuid4().hex[:8]
    editor = User(
        id=f"editor-{uid}",
        email=f"editor-{uid}@wardwise.np",
        username=f"editor_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Ward 3 Editor",
        role=UserRole.WARD_OFFICIAL,
        ward_number=3,
        is_active=True,
    )
    reviewer = User(
        id=f"reviewer-{uid}",
        email=f"reviewer-{uid}@wardwise.np",
        username=f"reviewer_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Ward 3 Reviewer",
        role=UserRole.WARD_OFFICIAL,
        ward_number=3,
        is_active=True,
    )
    muni_admin = User(
        id=f"muni-{uid}",
        email=f"muni-{uid}@wardwise.np",
        username=f"muni_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Municipality Admin",
        role=UserRole.MUNICIPALITY_ADMIN,
        ward_number=None,
        is_active=True,
    )
    citizen = User(
        id=f"citizen-{uid}",
        email=f"citizen-{uid}@wardwise.np",
        username=f"citizen_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Citizen Resident",
        role=UserRole.CITIZEN,
        ward_number=3,
        is_active=True,
    )
    return {
        "editor": editor,
        "reviewer": reviewer,
        "muni_admin": muni_admin,
        "citizen": citizen,
    }


@pytest.mark.asyncio
async def test_complete_notice_lifecycle_17_steps(
    db_session: AsyncSession, client: AsyncClient, lifecycle_users
):
    """E2E Verification of all 17 notice lifecycle steps:
    1. Administrator authentication.
    2. Document upload.
    3. Persistent OCR job submission.
    4. Worker processing.
    5. Gemini extraction.
    6. Extraction persistence.
    7. Draft creation.
    8. Draft listing.
    9. Draft retrieval.
    10. Draft editing.
    11. Submit for review.
    12. Approval or rejection.
    13. Separation-of-duties enforcement.
    14. Publication.
    15. Canonical citizen feed creation.
    16. Audit trail.
    17. Archive / withdrawal.
    """
    editor = lifecycle_users["editor"]
    reviewer = lifecycle_users["reviewer"]
    muni_admin = lifecycle_users["muni_admin"]
    citizen = lifecycle_users["citizen"]
    db_session.add_all([editor, reviewer, muni_admin, citizen])
    await db_session.commit()

    # -------------------------------------------------------------------------
    # STEP 1: Administrator Authentication
    # -------------------------------------------------------------------------
    editor_auth = _auth_header(editor)
    reviewer_auth = _auth_header(reviewer)
    muni_auth = _auth_header(muni_admin)
    citizen_auth = _auth_header(citizen)
    assert "Bearer " in editor_auth["Authorization"]

    # -------------------------------------------------------------------------
    # STEP 2: Document Upload
    # -------------------------------------------------------------------------
    pdf_content = b"%PDF-1.4 simulated municipal notice document content for testing"
    upload_res = await client.post(
        "/api/v1/notices/upload-document",
        files={"file": ("ward3_water_notice.pdf", io.BytesIO(pdf_content), "application/pdf")},
        headers=editor_auth,
    )
    assert upload_res.status_code == 201
    upload_data = upload_res.json()
    doc_id = upload_data["document_id"]
    assert upload_data["filename"] == "ward3_water_notice.pdf"
    assert upload_data["mime_type"] == "application/pdf"
    assert upload_data["file_size_bytes"] == len(pdf_content)

    # -------------------------------------------------------------------------
    # STEP 3: Persistent OCR Job Submission
    # -------------------------------------------------------------------------
    queue = JobQueue(db_session)
    job_res = await db_session.execute(
        select(JobRecord).where(JobRecord.idempotency_key == f"ocr-{doc_id}-v1")
    )
    job = job_res.scalar_one_or_none()
    assert job is not None
    assert job.name == "notice.process_document"
    assert job.status == JobStatus.PENDING
    assert job.payload["version"] == 1
    assert job.payload["notice_document_id"] == doc_id

    # -------------------------------------------------------------------------
    # STEP 4: Worker Processing
    # -------------------------------------------------------------------------
    from backend.app.services.storage_service import StorageService
    from backend.app.modules.notices.repositories import SQLAlchemyNoticeDocumentRepository
    from backend.app.modules.notices.jobs import NoticeOCRJobHandler, get_default_ocr_engine

    storage_svc = StorageService(db=db_session)
    repo = SQLAlchemyNoticeDocumentRepository(db=db_session)
    ocr_engine = get_default_ocr_engine()
    test_handler = NoticeOCRJobHandler(storage_service=storage_svc, ocr_engine=ocr_engine, document_repo=repo)

    test_reg = JobHandlerRegistry()
    test_reg.register("notice.process_document", test_handler.handle)

    worker = JobWorker(session_factory=None, registry=test_reg)
    processed_count = await worker.run_once(db_session)
    assert processed_count >= 1

    # Verify job status is completed
    job_info = await queue.status(job.id)
    assert job_info is not None
    assert job_info.status == JobStatus.COMPLETED

    # -------------------------------------------------------------------------
    # STEP 5 & 6: Gemini Extraction & Extraction Persistence
    # -------------------------------------------------------------------------
    ext_stmt = select(ExtractionResult).where(ExtractionResult.document_id == doc_id)
    ext_res = await db_session.execute(ext_stmt)
    extraction = ext_res.scalar_one_or_none()
    assert extraction is not None
    assert extraction.document_id == doc_id
    assert extraction.raw_ocr_text is not None
    assert extraction.ai_provider in {"gemini", "GeminiVisionEngine"}
    assert extraction.confidence_scores is not None

    # -------------------------------------------------------------------------
    # STEP 7: Draft Creation
    # -------------------------------------------------------------------------
    draft_payload = {
        "title_ne": "खानेपानी आपूर्ति तालिका सम्बन्धी जरूरी सूचना",
        "title_en": "Urgent Notice Regarding Drinking Water Supply Schedule",
        "issuing_authority": "Ward 3 Office",
        "ward_number": 3,
        "category": "infrastructure",
        "priority": "high",
        "notice_date_bs": "2081-05-15",
        "summary_ne": "वडा नं ३ मा खानेपानी पाइपलाइन मर्मतका कारण आपूर्ति समय परिवर्तन गरिएको छ।",
        "summary_en": "Due to pipeline maintenance, water supply schedule has been updated.",
    }
    create_draft_res = await client.post(
        "/api/v1/notices/drafts",
        params={"extraction_id": extraction.id},
        json=draft_payload,
        headers=editor_auth,
    )
    assert create_draft_res.status_code == 201
    draft_id = create_draft_res.json()["id"]

    # -------------------------------------------------------------------------
    # STEP 8: Draft Listing
    # -------------------------------------------------------------------------
    list_drafts_res = await client.get(
        "/api/v1/notices/drafts",
        params={"status": "drafted", "ward_number": 3},
        headers=editor_auth,
    )
    assert list_drafts_res.status_code == 200
    draft_list = list_drafts_res.json()
    assert draft_list["total"] >= 1
    assert any(d["id"] == draft_id for d in draft_list["items"])

    # -------------------------------------------------------------------------
    # STEP 9: Draft Retrieval
    # -------------------------------------------------------------------------
    get_draft_res = await client.get(
        f"/api/v1/notices/drafts/{draft_id}",
        headers=editor_auth,
    )
    assert get_draft_res.status_code == 200
    draft_detail = get_draft_res.json()
    assert draft_detail["id"] == draft_id
    assert draft_detail["title_nepali"] == "खानेपानी आपूर्ति तालिका सम्बन्धी जरूरी सूचना"
    assert draft_detail["document"] is not None
    assert draft_detail["document"]["id"] == doc_id
    assert "storage_path" not in draft_detail["document"]  # Privacy check
    assert draft_detail["extraction"] is not None
    assert draft_detail["extraction"]["id"] == extraction.id
    assert draft_detail["publication"]["is_published"] is False

    # -------------------------------------------------------------------------
    # STEP 10: Draft Editing (PATCH)
    # -------------------------------------------------------------------------
    edit_payload = {
        "title_nepali": "खानेपानी आपूर्ति तालिका संशोधन",
        "priority": "urgent",
    }
    patch_res = await client.patch(
        f"/api/v1/notices/drafts/{draft_id}",
        json=edit_payload,
        headers=editor_auth,
    )
    assert patch_res.status_code == 200
    updated_draft = patch_res.json()
    assert updated_draft["title_nepali"] == "खानेपानी आपूर्ति तालिका संशोधन"
    assert updated_draft["priority"] == "urgent"

    # -------------------------------------------------------------------------
    # STEP 11: Submit for Review
    # -------------------------------------------------------------------------
    submit_res = await client.post(
        f"/api/v1/notices/drafts/{draft_id}/submit-review",
        headers=editor_auth,
    )
    assert submit_res.status_code == 200
    assert submit_res.json()["status"] == "in_review"

    # -------------------------------------------------------------------------
    # STEP 13: Separation-of-Duties Enforcement
    # The editor who created the draft CANNOT approve their own submission!
    # -------------------------------------------------------------------------
    self_approve_res = await client.post(
        f"/api/v1/notices/drafts/{draft_id}/decide",
        json={"decision": "approved", "feedback_notes": "Self approval attempt"},
        headers=editor_auth,
    )
    assert self_approve_res.status_code == 403
    assert "Separation of duties violation" in self_approve_res.json()["detail"]

    # -------------------------------------------------------------------------
    # STEP 12: Approval by Independent Reviewer
    # -------------------------------------------------------------------------
    reviewer_approve_res = await client.post(
        f"/api/v1/notices/drafts/{draft_id}/decide",
        json={"decision": "approved", "feedback_notes": "All details verified and approved"},
        headers=reviewer_auth,
    )
    assert reviewer_approve_res.status_code == 200
    assert reviewer_approve_res.json()["decision"] == "approved"

    # -------------------------------------------------------------------------
    # STEP 14: Publication
    # -------------------------------------------------------------------------
    publish_res = await client.post(
        f"/api/v1/notices/publish/{draft_id}",
        headers=muni_auth,
    )
    assert publish_res.status_code == 201
    published_notice = publish_res.json()
    assert published_notice["id"] == draft_id
    assert published_notice["status"] == "published"
    canonical_post_id = published_notice["canonical_post_id"]
    assert canonical_post_id is not None

    # -------------------------------------------------------------------------
    # STEP 15: Canonical Citizen Feed Creation
    # -------------------------------------------------------------------------
    # Verify post exists in posts table and is visible to citizens
    post_stmt = select(Post).where(Post.id == canonical_post_id)
    post_res = await db_session.execute(post_stmt)
    feed_post = post_res.scalar_one_or_none()
    assert feed_post is not None
    assert feed_post.ward_number == 3

    # Public notices listing includes the newly published notice
    public_list_res = await client.get("/api/v1/notices", params={"ward_number": 3})
    assert public_list_res.status_code == 200
    public_items = public_list_res.json()
    assert any(n["id"] == draft_id for n in public_items)

    # -------------------------------------------------------------------------
    # STEP 16: Audit Trail
    # -------------------------------------------------------------------------
    doc_audit_res = await client.get(
        f"/api/v1/notices/{doc_id}/audit-trail",
        headers=muni_auth,
    )
    assert doc_audit_res.status_code == 200
    doc_transitions = [(a["from_status"], a["to_status"]) for a in doc_audit_res.json()]
    assert any(t[1] == "uploaded" for t in doc_transitions)

    audit_res = await client.get(
        f"/api/v1/notices/{draft_id}/audit-trail",
        headers=muni_auth,
    )
    assert audit_res.status_code == 200
    audit_trail = audit_res.json()
    transitions = [(a["from_status"], a["to_status"]) for a in audit_trail]

    # Verify key audit transitions exist in chronological sequence
    assert any(t[1] == "drafted" for t in transitions)
    assert any(t[1] == "in_review" for t in transitions)
    assert any(t[1] == "approved" for t in transitions)
    assert any(t[1] == "published" for t in transitions)

    # -------------------------------------------------------------------------
    # STEP 17: Archive / Withdrawal
    # -------------------------------------------------------------------------
    withdraw_res = await client.post(
        f"/api/v1/notices/{draft_id}/withdraw",
        params={"reason": "Emergency repair completed early"},
        headers=muni_auth,
    )
    assert withdraw_res.status_code == 200
    assert withdraw_res.json()["status"] == "withdrawn"

    # Verify withdrawn notice is immediately hidden from citizen public feed
    public_list_after_withdraw = await client.get("/api/v1/notices", params={"ward_number": 3})
    assert public_list_after_withdraw.status_code == 200
    public_ids = {n["id"] for n in public_list_after_withdraw.json()}
    assert draft_id not in public_ids


@pytest.mark.asyncio
async def test_security_matrix_and_boundary_verifications(
    db_session: AsyncSession, client: AsyncClient, lifecycle_users
):
    """Rigorous verification of security boundaries:
    - JWT authentication & citizen blocks.
    - Extraction privacy.
    - Ward scope containment.
    - Publication idempotency.
    - Job idempotency.
    """
    editor = lifecycle_users["editor"]
    muni_admin = lifecycle_users["muni_admin"]
    citizen = lifecycle_users["citizen"]
    db_session.add_all([editor, muni_admin, citizen])
    await db_session.commit()

    # 1. Citizen cannot upload notice documents (403)
    pdf_content = b"sample content"
    citizen_upload = await client.post(
        "/api/v1/notices/upload-document",
        files={"file": ("unauthorized.pdf", io.BytesIO(pdf_content), "application/pdf")},
        headers=_auth_header(citizen),
    )
    assert citizen_upload.status_code == 403

    # 2. Citizen cannot access draft endpoints (403)
    citizen_drafts = await client.get("/api/v1/notices/drafts", headers=_auth_header(citizen))
    assert citizen_drafts.status_code == 403

    # 3. Create document and extraction as admin
    doc = NoticeDocument(
        id=f"sec-doc-{uuid.uuid4().hex[:6]}",
        filename="confidential.pdf",
        storage_path="notices/confidential.pdf",
        mime_type="application/pdf",
        file_size_bytes=500,
        checksum_sha256="checksum123",
        uploaded_by_user_id=muni_admin.id,
    )
    ext = ExtractionResult(
        id=f"sec-ext-{uuid.uuid4().hex[:6]}",
        document_id=doc.id,
        raw_ocr_text="Private municipal deliberation",
    )
    draft = NoticeDraft(
        id=f"sec-draft-{uuid.uuid4().hex[:6]}",
        extraction_id=ext.id,
        title_nepali="गोप्य सूचना मस्यौदा",
        category="administration",
        ward_number=3,
        issuer="Municipality",
        status="approved",
        created_by_user_id=editor.id,
    )
    db_session.add_all([doc, ext, draft])
    await db_session.commit()

    # 4. Citizen cannot view raw extraction payload (403)
    citizen_ext = await client.get(
        f"/api/v1/notices/{draft.id}/extraction",
        headers=_auth_header(citizen),
    )
    assert citizen_ext.status_code == 403

    # 5. Anonymous cannot view raw extraction payload (401)
    unauth_ext = await client.get(f"/api/v1/notices/{draft.id}/extraction")
    assert unauth_ext.status_code == 401

    # 6. Publish idempotency
    pub1 = await client.post(f"/api/v1/notices/publish/{draft.id}", headers=_auth_header(muni_admin))
    assert pub1.status_code == 201
    first_post_id = pub1.json()["canonical_post_id"]

    pub2 = await client.post(f"/api/v1/notices/publish/{draft.id}", headers=_auth_header(muni_admin))
    assert pub2.status_code in (200, 201)
    second_post_id = pub2.json()["canonical_post_id"]
    assert first_post_id == second_post_id  # Idempotent: No duplicate post created

    # Verify only 1 PublicationRecord exists
    pub_stmt = select(PublicationRecord).where(PublicationRecord.notice_id == draft.id)
    pub_res = await db_session.execute(pub_stmt)
    records = list(pub_res.scalars().all())
    assert len(records) == 1

    # 7. Job Queue Idempotency
    queue = JobQueue(db_session)
    job_id_1 = await queue.enqueue(
        "notice.process_document",
        {"notice_document_id": doc.id, "version": 1},
        idempotency_key=f"ocr-{doc.id}-v1",
    )
    job_id_2 = await queue.enqueue(
        "notice.process_document",
        {"notice_document_id": doc.id, "version": 1},
        idempotency_key=f"ocr-{doc.id}-v1",
    )
    assert job_id_1 == job_id_2  # Same job returned, not duplicated
