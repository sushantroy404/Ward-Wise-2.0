"""Phase 7 Tests: Government Notices API, IDOR, Reprocess, and Archive."""

import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException
from backend.app.models.user import User, UserRole
from backend.app.modules.notices.api import (
    archive_notice,
    get_notice,
    get_notice_document,
    list_notices,
    reprocess_notice_document,
)
from backend.app.modules.notices.models import GovernmentNotice, NoticeDocument


async def _create_user(db: AsyncSession, role: UserRole = UserRole.CITIZEN) -> User:
    u = User(
        id=str(uuid.uuid4()),
        email=f"u_{uuid.uuid4().hex[:6]}@example.com",
        username=f"u_{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        full_name="Test User",
        role=role,
        is_active=True,
    )
    db.add(u)
    await db.flush()
    return u


@pytest.mark.asyncio
async def test_notices_list_get_document_idor_reprocess_and_archive(db_session: AsyncSession):
    citizen = await _create_user(db_session, UserRole.CITIZEN)
    official = await _create_user(db_session, UserRole.WARD_OFFICIAL)

    doc = NoticeDocument(
        id=str(uuid.uuid4()),
        filename="notice.pdf",
        storage_path="notice_document/abc.pdf",
        mime_type="application/pdf",
        file_size_bytes=123,
        checksum_sha256="a" * 64,
        uploaded_by_user_id=official.id,
    )
    db_session.add(doc)
    await db_session.flush()

    notice = GovernmentNotice(
        id=str(uuid.uuid4()),
        title_nepali="वडा ४ कर सूचना",
        title_english="Ward 4 Tax Notice",
        issuer="Dhulikhel Municipality",
        ward_number=4,
        status="published",
        original_document_id=doc.id,
        published_by_user_id=official.id,
    )
    db_session.add(notice)
    await db_session.flush()

    # List & Get
    items = await list_notices(ward_number=4, db=db_session)
    assert any(i["id"] == notice.id for i in items)
    fetched = await get_notice(notice.id, db=db_session)
    assert fetched.id == notice.id

    # IDOR: citizen cannot access raw source document or reprocess
    with pytest.raises(ForbiddenException):
        await get_notice_document(notice.id, db=db_session, current_user=citizen)
    with pytest.raises(ForbiddenException):
        await reprocess_notice_document(notice.id, db=db_session, current_user=citizen)

    # Official can access signed URL & reprocess
    doc_resp = await get_notice_document(notice.id, db=db_session, current_user=official)
    assert "signed_url" in doc_resp
    reproc = await reprocess_notice_document(notice.id, db=db_session, current_user=official)
    assert reproc["status"] == "queued"

    # Soft archive
    arch = await archive_notice(notice.id, db=db_session, current_user=official)
    assert arch["status"] == "archived"
    items_after = await list_notices(ward_number=4, db=db_session)
    assert not any(i["id"] == notice.id for i in items_after)
