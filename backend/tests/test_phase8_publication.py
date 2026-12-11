"""Phase 8 Integration Test: Notice Publication into Canonical Feed (Idempotent & Withdraw)."""

import uuid
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.post import Post, PostSourceType, PostStatus, PostType
from backend.app.services.post_service import PostService


@pytest.mark.asyncio
async def test_notice_publish_idempotent_and_withdraw(db_session: AsyncSession):
    svc = PostService()
    notice_id = str(uuid.uuid4())
    payload = {
        "body": "Official Ward 4 Water Supply Schedule",
        "type": PostType.NOTICE,
        "language": "en",
        "media_attachments": [{"storage_key": "notice_document/abc.pdf", "mime_type": "application/pdf"}],
    }

    # 1. Publish notice as system/government
    p1 = await svc.create_post(
        db=db_session,
        source_type="government_notice",
        source_id=notice_id,
        author=None,
        payload=payload,
        system=True,
    )
    assert p1.author_id is None
    assert p1.source_type == PostSourceType.GOVERNMENT_NOTICE
    assert p1.source_id == notice_id
    assert p1.status == PostStatus.PUBLISHED

    # 2. Idempotent second publish returns same post (appears in feed exactly once)
    p2 = await svc.create_post(
        db=db_session,
        source_type="government_notice",
        source_id=notice_id,
        author=None,
        payload=payload,
        system=True,
    )
    assert p1.id == p2.id

    count_res = await db_session.execute(
        select(func.count(Post.id)).where(
            Post.source_type == PostSourceType.GOVERNMENT_NOTICE,
            Post.source_id == notice_id,
        )
    )
    assert count_res.scalar() == 1

    # 3. Withdraw hides post without deleting record
    withdrawn = await svc.withdraw_post_by_source(db_session, "government_notice", notice_id)
    assert withdrawn == 1
    await db_session.refresh(p1)
    assert p1.status == PostStatus.REMOVED
    assert p1.is_deleted is False
