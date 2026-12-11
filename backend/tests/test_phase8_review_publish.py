"""Phase 8 Tests: Drafting, Review, Publication, Withdrawal, and Audit."""

import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException
from backend.app.models.post import PostStatus
from backend.app.models.user import User, UserRole
from backend.app.modules.notices.api import get_notice_audit_log, withdraw_published_notice
from backend.app.modules.notices.models import GovernmentNotice
from backend.app.services.post_service import PostService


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
async def test_withdraw_and_audit_log_immutability(db_session: AsyncSession):
    citizen = await _create_user(db_session, UserRole.CITIZEN)
    official = await _create_user(db_session, UserRole.WARD_OFFICIAL)

    notice = GovernmentNotice(
        id=str(uuid.uuid4()),
        title_nepali="वडा ४ सूचना",
        title_english="Ward 4 Notice",
        issuer="Dhulikhel Municipality",
        ward_number=4,
        status="published",
        published_by_user_id=official.id,
    )
    db_session.add(notice)
    await db_session.flush()

    post_svc = PostService()
    post = await post_svc.create_post(
        db=db_session,
        source_type="government_notice",
        source_id=notice.id,
        author=None,
        payload={"body": "Ward 4 Notice"},
        system=True,
    )
    assert post.status == PostStatus.PUBLISHED

    # Unauthorized citizen cannot withdraw or view audit
    with pytest.raises(ForbiddenException):
        await withdraw_published_notice(notice.id, db=db_session, current_user=citizen)
    with pytest.raises(ForbiddenException):
        await get_notice_audit_log(notice.id, db=db_session, current_user=citizen)

    # Official withdraws notice -> post hidden, audit event appended
    res = await withdraw_published_notice(notice.id, reason="Superseded", db=db_session, current_user=official)
    assert res["status"] == "withdrawn"

    await db_session.refresh(post)
    assert post.status == PostStatus.REMOVED

    audit_entries = await get_notice_audit_log(notice.id, db=db_session, current_user=official)
    assert len(audit_entries) == 1
    assert audit_entries[0]["to_status"] == "withdrawn"
    assert audit_entries[0]["reason"] == "Superseded"
