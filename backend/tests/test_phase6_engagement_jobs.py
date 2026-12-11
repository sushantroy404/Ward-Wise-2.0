"""Phase 6 Tests: Job-Based Delivery, Reminders, and Community Media Policy (Person 2)."""

import io
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException
from backend.app.models.job_record import JobRecord, JobStatus
from backend.app.models.user import User, UserRole
from backend.app.modules.notifications.jobs import (
    EngagementJobHandlers,
    register_engagement_jobs_and_policies,
)
from backend.app.modules.notifications.models import Notification
from backend.app.services.job_queue import (
    InlineJobQueue,
    JobHandlerRegistry,
    JobQueue,
    JobWorker,
)
from backend.app.services.storage_service import LocalStorageBackend, StorageService

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


async def _create_user(db: AsyncSession, name: str) -> User:
    u = User(
        id=str(uuid.uuid4()),
        email=f"{name}_{uuid.uuid4().hex[:6]}@example.com",
        username=f"{name}_{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        full_name=f"User {name}",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db.add(u)
    await db.flush()
    return u


@pytest.mark.asyncio
async def test_duplicate_job_delivery_produces_single_notification(db_session: AsyncSession):
    user = await _create_user(db_session, "rem_u")

    @asynccontextmanager
    async def session_ctx():
        yield db_session

    handlers = EngagementJobHandlers(session_factory=session_ctx)
    reg = JobHandlerRegistry()
    reg.register("events.send_reminder", handlers.handle_event_reminder)
    q = InlineJobQueue(registry=reg)

    payload = {"event_id": "ev-1", "user_id": user.id, "window": "24h", "event_title": "Ward Meeting"}
    j1 = await q.enqueue("events.send_reminder", payload, idempotency_key="rem:ev-1:24h:" + user.id)
    j2 = await q.enqueue("events.send_reminder", payload, idempotency_key="rem:ev-1:24h:" + user.id)
    assert j1 == j2

    # Even if handler is invoked directly a second time without queue deduplication, DB group_key prevents duplicate
    res2 = await handlers.handle_event_reminder(payload)
    assert res2["status"] == "duplicate_skipped"

    count_res = await db_session.execute(
        select(func.count(Notification.id)).where(Notification.recipient_id == user.id)
    )
    assert count_res.scalar() == 1


@pytest.mark.asyncio
async def test_channel_dispatch_failure_retries_and_succeeds(db_session: AsyncSession):
    class FlakyChannel:
        def __init__(self) -> None:
            self.calls = 0

        async def send_push(self, user_id, title, body, data=None) -> bool:
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("Push gateway timeout")
            return True

        async def send_email(self, user_id, subject, body) -> bool:
            return True

    @asynccontextmanager
    async def session_ctx():
        yield db_session

    channel = FlakyChannel()
    handlers = EngagementJobHandlers(session_factory=session_ctx, channel=channel)
    reg = JobHandlerRegistry()
    reg.register("notifications.dispatch_channel", handlers.handle_dispatch_channel)

    q = JobQueue(db_session)
    job_id = await q.enqueue(
        "notifications.dispatch_channel",
        {"channel": "push", "user_id": "u1", "title": "Hi", "body": "Test"},
        max_attempts=3,
    )

    worker = JobWorker(session_factory=None, registry=reg)
    await worker.run_once(db_session)
    assert (await q.status(job_id)).status == JobStatus.FAILED

    # Make due and retry
    await db_session.execute(
        update(JobRecord).where(JobRecord.id == job_id).values(run_at=datetime.now(timezone.utc) - timedelta(seconds=1))
    )
    await worker.run_once(db_session)
    assert (await q.status(job_id)).status == JobStatus.COMPLETED
    assert channel.calls == 2


@pytest.mark.asyncio
async def test_private_community_media_access_denied(tmp_path, db_session: AsyncSession):
    owner = await _create_user(db_session, "media_owner")
    other = await _create_user(db_session, "media_other")

    register_engagement_jobs_and_policies()
    svc = StorageService(db=db_session, backend=LocalStorageBackend(str(tmp_path)))

    obj = await svc.put(
        io.BytesIO(PNG_BYTES),
        filename="cover.png",
        content_type="image/png",
        owner_id=owner.id,
        purpose="community_media",
        actor=owner,
    )

    # Owner can read
    stream = await svc.get_stream(obj.key, actor=owner)
    assert stream.read() == PNG_BYTES

    # Non-owner denied
    with pytest.raises(ForbiddenException):
        await svc.get_stream(obj.key, actor=other)
