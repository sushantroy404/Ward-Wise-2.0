# backend/tests/test_notice_service_and_events.py
"""Comprehensive Unit and Lifecycle Tests for NoticeService and Event Emission.

Phase 5 (Person 3) requirements:
1. Lifecycle transitions & state machine enforcement.
2. Domain event emissions (notice.processing_started, notice.extracted,
   notice.submitted_for_review, notice.approved, notice.rejected, notice.published).
3. Separation of duties: Reviewer cannot approve their own submission if configured.
4. Role checks: notice_editor, notice_reviewer, notice_publisher.
5. Audit trail completeness across every transition.
6. Idempotent publication (re-publishing doesn't duplicate canonical posts).
"""

from datetime import date, datetime
import io
import pytest
from fastapi import BackgroundTasks, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import (
    BadRequestException,
    ForbiddenException,
    NotFoundException,
)
from backend.app.db.base import Base
from backend.app.models.user import User, UserRole
from backend.app.modules.notices.domain_schemas import (
    NoticeContact,
    NoticeExtractionResult,
    NoticeMetadata,
    NoticeStatus,
)
from backend.app.modules.notices.models import (
    ExtractionResult,
    GovernmentNotice,
    NoticeAuditEvent,
    NoticeDocument,
    NoticeDraft,
    PublicationRecord,
    ReviewDecision,
)
from backend.app.modules.notices.service import NoticeService
from backend.tests.conftest import test_engine


# ------------------------------------------------------------------------------
# Test Fakes & Spies
# ------------------------------------------------------------------------------

class FakeStorageService:
    def __init__(self):
        self.files = {}

    async def save_file(self, file: UploadFile, subfolder=None):
        content = await file.read()
        await file.seek(0)
        path = f"uploads/{subfolder or 'root'}/{file.filename}"
        self.files[path] = content
        return {"path": path, "filename": file.filename, "size": len(content)}

    async def get_file_bytes(self, filename: str, subfolder=None) -> bytes:
        return self.files.get(f"uploads/{subfolder or 'root'}/{filename}", b"")


class FakeJobQueue:
    def __init__(self):
        self.jobs = []

    def enqueue(self, background_tasks: BackgroundTasks, func, *args, **kwargs):
        self.jobs.append((func, args, kwargs))


class FakeDomainEventBus:
    def __init__(self):
        self.emitted_events = []
        self._handlers = {}

    def subscribe(self, event_type: str, handler):
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def emit(self, event_type: str, payload: dict):
        self.emitted_events.append((event_type, payload))
        for h in self._handlers.get(event_type, []):
            res = h(event_type, payload)
            if hasattr(res, "__await__"):
                await res


class FakePostService:
    def __init__(self):
        self.created_posts = []

    async def create_post(
        self,
        db: AsyncSession,
        source_type="global",
        source_id=None,
        author=None,
        payload=None,
        system=False,
    ):
        post_obj = type("PostMock", (), {
            "id": f"post_{source_id}",
            "source_type": source_type,
            "source_id": source_id,
            "system": system,
        })()
        self.created_posts.append(post_obj)
        return post_obj


# ------------------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------------------

@pytest.fixture(autouse=True)
async def setup_notice_tables():
    """Ensure notice tables are created in the test database schema."""
    async with test_engine.begin() as conn:
        # Notice tables are not in registry, so bind their metadata
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest.fixture
def fake_storage():
    return FakeStorageService()


@pytest.fixture
def fake_jobs():
    return FakeJobQueue()


@pytest.fixture
def fake_bus():
    return FakeDomainEventBus()


@pytest.fixture
def fake_post_service():
    return FakePostService()


@pytest.fixture
def service():
    return NoticeService(separation_of_duties_enabled=True)


@pytest.fixture
def editor_user():
    return User(
        id="user_editor_1",
        email="editor@wardwise.gov.np",
        username="editor1",
        hashed_password="pw",
        full_name="Ward Editor",
        role=UserRole.WARD_OFFICIAL,
        ward_number=4,
    )


@pytest.fixture
def reviewer_user():
    return User(
        id="user_reviewer_2",
        email="reviewer@wardwise.gov.np",
        username="reviewer1",
        hashed_password="pw",
        full_name="Admin Reviewer",
        role=UserRole.MUNICIPALITY_ADMIN,
        ward_number=4,
    )


@pytest.fixture
def publisher_user():
    return User(
        id="user_publisher_3",
        email="publisher@wardwise.gov.np",
        username="publisher1",
        hashed_password="pw",
        full_name="Super Publisher",
        role=UserRole.SUPER_ADMIN,
    )


@pytest.fixture
def citizen_user():
    return User(
        id="user_citizen_4",
        email="citizen@example.com",
        username="citizen1",
        hashed_password="pw",
        full_name="Regular Citizen",
        role=UserRole.CITIZEN,
    )


# ------------------------------------------------------------------------------
# Tests
# ------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_full_notice_lifecycle_and_events(
    db_session: AsyncSession,
    service: NoticeService,
    fake_storage: FakeStorageService,
    fake_jobs: FakeJobQueue,
    fake_bus: FakeDomainEventBus,
    fake_post_service: FakePostService,
    editor_user: User,
    reviewer_user: User,
    publisher_user: User,
):
    """Test full notice lifecycle from upload to publish and archive with event verification."""
    # 1. Attach Document
    file_bytes = b"%PDF-1.4 Fake Official Notice Content"
    upload_file = UploadFile(
        filename="ward4_notice.pdf",
        file=io.BytesIO(file_bytes),
        headers={"content-type": "application/pdf"},
    )

    doc = await service.attach_document(
        db=db_session,
        file=upload_file,
        actor=editor_user,
        storage_service=fake_storage,
        request_id="req-101",
    )
    assert doc.id is not None
    assert doc.filename == "ward4_notice.pdf"
    assert doc.file_size_bytes == len(file_bytes)
    assert doc.checksum_sha256 is not None

    # Verify audit event for upload
    audit_events = await service.get_audit_trail(db_session, doc.id)
    assert len(audit_events) == 1
    assert audit_events[0].from_status == "none"
    assert audit_events[0].to_status == NoticeStatus.UPLOADED.value
    assert audit_events[0].request_id == "req-101"

    # 2. Start Processing (Enqueue OCR Job)
    bg_tasks = BackgroundTasks()
    dummy_ocr = lambda doc_id: None
    await service.start_processing(
        db=db_session,
        document_id=doc.id,
        actor=editor_user,
        job_queue=fake_jobs,
        event_bus=fake_bus,
        background_tasks=bg_tasks,
        ocr_task_fn=dummy_ocr,
        request_id="req-102",
    )
    assert len(fake_jobs.jobs) == 1
    assert fake_jobs.jobs[0][0] == dummy_ocr

    # Event check
    assert len(fake_bus.emitted_events) == 1
    ev_type, payload = fake_bus.emitted_events[0]
    assert ev_type == "notice.processing_started"
    assert payload["document_id"] == doc.id
    assert payload["actor_id"] == editor_user.id

    # 3. Save Extraction
    ext_payload = {
        "extracted_fields": {"title_ne": "वडा नं ४ सूचना", "ward_number": 4},
        "confidence_scores": {"title_ne": 0.95},
        "raw_text": "वडा नं ४ सूचना ...",
    }
    ext_rec = await service.save_extraction(
        db=db_session,
        document_id=doc.id,
        extraction=ext_payload,
        actor=editor_user,
        event_bus=fake_bus,
        request_id="req-103",
    )
    assert ext_rec.document_id == doc.id
    assert fake_bus.emitted_events[-1][0] == "notice.extracted"
    assert fake_bus.emitted_events[-1][1]["extraction_id"] == ext_rec.id

    # 4. Create Draft
    meta = NoticeMetadata(
        title_ne="खानेपानी मर्मत सम्बन्धी अत्यन्त जरुरी सूचना",
        title_en="Urgent Notice Regarding Water Supply Maintenance",
        issuing_authority="Ward Office 4",
        ward_number=4,
        category="infrastructure",
        priority="urgent",
        notice_date_bs="2081-01-15",
        summary_ne="खानेपानी पाइप मर्मत हुने भएकाले आपूर्ति बन्द रहनेछ।",
    )
    draft = await service.create_draft(
        db=db_session,
        actor=editor_user,
        metadata=meta,
        extraction_id=ext_rec.id,
        request_id="req-104",
    )
    assert draft.status == NoticeStatus.DRAFTED.value
    assert draft.created_by_user_id == editor_user.id

    # 5. Submit for Review
    await service.submit_for_review(
        db=db_session,
        draft_id=draft.id,
        actor=editor_user,
        event_bus=fake_bus,
        request_id="req-105",
    )
    assert draft.status == NoticeStatus.IN_REVIEW.value
    assert fake_bus.emitted_events[-1][0] == "notice.submitted_for_review"

    # 6. Review Decision: Approve
    review = await service.review_decision(
        db=db_session,
        draft_id=draft.id,
        reviewer=reviewer_user,
        decision="approved",
        event_bus=fake_bus,
        notes="Verified and approved for publication",
        request_id="req-106",
    )
    assert draft.status == NoticeStatus.APPROVED.value
    assert review.decision == "approved"
    assert fake_bus.emitted_events[-1][0] == "notice.approved"

    # 7. Publish Notice via PostService (canonical post)
    notice = await service.publish(
        db=db_session,
        draft_id=draft.id,
        publisher=publisher_user,
        post_service=fake_post_service,
        event_bus=fake_bus,
        request_id="req-107",
    )
    assert notice.status == NoticeStatus.PUBLISHED.value
    assert notice.canonical_post_id == f"post_{draft.id}"
    assert len(fake_post_service.created_posts) == 1
    assert fake_bus.emitted_events[-1][0] == "notice.published"
    assert fake_bus.emitted_events[-1][1]["notice_id"] == notice.id

    # 8. Archive Notice
    archived = await service.archive(
        db=db_session,
        notice_id=notice.id,
        actor=publisher_user,
        reason="Notice term expired",
        request_id="req-108",
    )
    assert archived.status == NoticeStatus.ARCHIVED.value

    # Check complete audit trail
    trail = await service.get_audit_trail(db_session, draft.id)
    assert len(trail) >= 5
    statuses = [(t.from_status, t.to_status) for t in trail]
    assert ("extracted", "drafted") in statuses
    assert ("drafted", "in_review") in statuses
    assert ("in_review", "approved") in statuses
    assert ("approved", "published") in statuses
    assert ("published", "archived") in statuses


@pytest.mark.asyncio
async def test_separation_of_duties_enforcement(
    db_session: AsyncSession,
    service: NoticeService,
    fake_bus: FakeDomainEventBus,
    editor_user: User,
):
    """Enforce that the author who drafted a notice cannot approve their own submission."""
    # Draft created by editor_user
    meta = NoticeMetadata(
        title_ne="वडा भेला सम्बन्धी सूचना",
        issuing_authority="वडा कार्यालय",
        ward_number=4,
    )
    draft = await service.create_draft(db_session, actor=editor_user, metadata=meta)
    await service.submit_for_review(db_session, draft.id, actor=editor_user, event_bus=fake_bus)

    # Attempt self-approval by same editor_user
    with pytest.raises(ForbiddenException) as exc_info:
        await service.review_decision(
            db=db_session,
            draft_id=draft.id,
            reviewer=editor_user,  # SAME USER
            decision="approved",
            event_bus=fake_bus,
        )
    assert "Separation of duties violation" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_separation_of_duties_disabled_toggle(
    db_session: AsyncSession,
    fake_bus: FakeDomainEventBus,
    editor_user: User,
):
    """Verify that when separation of duties is explicitly disabled, self-review is permitted."""
    permissive_service = NoticeService(separation_of_duties_enabled=False)
    meta = NoticeMetadata(
        title_ne="सडक बत्ती मर्मत",
        issuing_authority="वडा कार्यालय",
        ward_number=4,
    )
    draft = await permissive_service.create_draft(db_session, actor=editor_user, metadata=meta)
    await permissive_service.submit_for_review(db_session, draft.id, actor=editor_user, event_bus=fake_bus)

    review = await permissive_service.review_decision(
        db=db_session,
        draft_id=draft.id,
        reviewer=editor_user,
        decision="approved",
        event_bus=fake_bus,
    )
    assert review.decision == "approved"


@pytest.mark.asyncio
async def test_idempotent_publishing(
    db_session: AsyncSession,
    service: NoticeService,
    fake_bus: FakeDomainEventBus,
    fake_post_service: FakePostService,
    editor_user: User,
    reviewer_user: User,
    publisher_user: User,
):
    """Calling publish multiple times on the same notice must not create duplicate posts or errors."""
    meta = NoticeMetadata(
        title_ne="बाढी पहिरो पूर्व सतर्कता",
        issuing_authority="विपद् व्यवस्थापन समिति",
        ward_number=4,
    )
    draft = await service.create_draft(db_session, actor=editor_user, metadata=meta)
    await service.submit_for_review(db_session, draft.id, actor=editor_user, event_bus=fake_bus)
    await service.review_decision(db_session, draft.id, reviewer=reviewer_user, decision="approved", event_bus=fake_bus)

    # First publish
    notice1 = await service.publish(
        db=db_session,
        draft_id=draft.id,
        publisher=publisher_user,
        post_service=fake_post_service,
        event_bus=fake_bus,
    )
    assert len(fake_post_service.created_posts) == 1
    post_count_first = len(fake_post_service.created_posts)

    # Second publish call (idempotent retry)
    notice2 = await service.publish(
        db=db_session,
        draft_id=draft.id,
        publisher=publisher_user,
        post_service=fake_post_service,
        event_bus=fake_bus,
    )
    # Post count must NOT increase
    assert len(fake_post_service.created_posts) == post_count_first
    assert notice1.id == notice2.id
    assert notice2.status == NoticeStatus.PUBLISHED.value


@pytest.mark.asyncio
async def test_illegal_state_transitions(
    db_session: AsyncSession,
    service: NoticeService,
    fake_bus: FakeDomainEventBus,
    fake_post_service: FakePostService,
    editor_user: User,
    publisher_user: User,
):
    """Directly jumping states (e.g. drafted -> published without approval) must be rejected."""
    meta = NoticeMetadata(
        title_ne="अवैध संक्रमण परीक्षण",
        issuing_authority="वडा कार्यालय",
        ward_number=4,
    )
    draft = await service.create_draft(db_session, actor=editor_user, metadata=meta)

    # Attempt to publish draft directly while still in 'drafted' status (not approved)
    with pytest.raises(ValueError) as exc:
        await service.publish(
            db=db_session,
            draft_id=draft.id,
            publisher=publisher_user,
            post_service=fake_post_service,
            event_bus=fake_bus,
        )
    assert "Invalid NoticeStatus transition" in str(exc.value)


@pytest.mark.asyncio
async def test_role_authorization_failures(
    db_session: AsyncSession,
    service: NoticeService,
    citizen_user: User,
):
    """Citizen users must be forbidden from performing administrative notice actions."""
    # Citizen cannot attach document
    upload_file = UploadFile(filename="test.pdf", file=io.BytesIO(b"data"))
    with pytest.raises(ForbiddenException):
        await service.attach_document(
            db=db_session,
            file=upload_file,
            actor=citizen_user,
            storage_service=FakeStorageService(),
        )

    # Citizen cannot create draft
    meta = NoticeMetadata(title_ne="अनधिकृत सूचना", issuing_authority="Test")
    with pytest.raises(ForbiddenException):
        await service.create_draft(db=db_session, actor=citizen_user, metadata=meta)


@pytest.mark.asyncio
async def test_review_decision_rejection_flow(
    db_session: AsyncSession,
    service: NoticeService,
    fake_bus: FakeDomainEventBus,
    editor_user: User,
    reviewer_user: User,
):
    """Rejection should update status to rejected, log audit, and emit notice.rejected."""
    meta = NoticeMetadata(
        title_ne="गलत सूचना",
        issuing_authority="वडा कार्यालय",
        ward_number=4,
    )
    draft = await service.create_draft(db_session, actor=editor_user, metadata=meta)
    await service.submit_for_review(db_session, draft.id, actor=editor_user, event_bus=fake_bus)

    review = await service.review_decision(
        db=db_session,
        draft_id=draft.id,
        reviewer=reviewer_user,
        decision="rejected",
        notes="Please fix the issuing date in BS",
        event_bus=fake_bus,
    )
    assert draft.status == NoticeStatus.REJECTED.value
    assert review.decision == "rejected"
    assert fake_bus.emitted_events[-1][0] == "notice.rejected"
    assert fake_bus.emitted_events[-1][1]["decision"] == "rejected"
