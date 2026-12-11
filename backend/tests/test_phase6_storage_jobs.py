"""Phase 6 Tests: Secure File Storage and Background Jobs."""

import io
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import BadRequestException, ForbiddenException
from backend.app.models.job_record import JobRecord, JobStatus
from backend.app.models.user import User, UserRole
from backend.app.services.job_queue import (
    InlineJobQueue,
    JobHandlerRegistry,
    JobQueue,
    JobWorker,
)
from backend.app.services.storage_service import (
    InMemoryStorage,
    LocalStorageBackend,
    StorageService,
    storage_policy_registry,
)

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"


async def _create_user(db: AsyncSession, name: str = "u") -> User:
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
async def test_storage_validation_traversal_size_and_signed_url(tmp_path, db_session: AsyncSession):
    user = await _create_user(db_session, "store_u")
    backend = LocalStorageBackend(str(tmp_path), secret_key="test-secret")
    svc = StorageService(db=db_session, backend=backend)

    # 1. Valid PNG upload
    obj = await svc.put(
        io.BytesIO(PNG_BYTES),
        filename="../../etc/passwd.png",  # original filename ignored; random key used
        content_type="image/png",
        owner_id=user.id,
        purpose="avatar",
    )
    assert obj.key.startswith("avatar/")
    assert "passwd" not in obj.key
    assert obj.content_type == "image/png"
    assert await svc.exists(obj.key)

    # 2. Path traversal protection on backend
    with pytest.raises(BadRequestException):
        await backend.get_stream("../secret.txt")

    # 3. Spoofed MIME / invalid magic bytes rejected
    with pytest.raises(BadRequestException):
        await svc.put(
            io.BytesIO(b"not-a-real-png"),
            filename="fake.png",
            content_type="image/png",
            owner_id=user.id,
            purpose="avatar",
        )

    # 4. Size limit per purpose
    storage_policy_registry.register("tiny", {"image/png"}, max_size_bytes=10)
    with pytest.raises(BadRequestException):
        await svc.put(
            io.BytesIO(PNG_BYTES),
            filename="big.png",
            content_type="image/png",
            owner_id=user.id,
            purpose="tiny",
        )

    # 5. Signed URL verification & expiry
    url = backend.signed_url(obj.key, expiry_seconds=60)
    assert "expires=" in url and "sig=" in url
    qs = dict(part.split("=") for part in url.split("?")[1].split("&"))
    assert backend.verify_signed_url(obj.key, int(qs["expires"]), qs["sig"]) is True
    assert backend.verify_signed_url(obj.key, 1, qs["sig"]) is False  # expired


@pytest.mark.asyncio
async def test_storage_purpose_authorization_and_in_memory_fake(tmp_path, db_session: AsyncSession):
    user = await _create_user(db_session, "auth_u")

    async def deny_all(actor, record):
        return False

    storage_policy_registry.register(
        "restricted_doc",
        {"application/pdf"},
        max_size_bytes=1024 * 1024,
        auth_check=deny_all,
    )
    svc = StorageService(db=db_session, backend=LocalStorageBackend(str(tmp_path)))
    with pytest.raises(ForbiddenException):
        await svc.put(
            io.BytesIO(PDF_BYTES),
            filename="doc.pdf",
            content_type="application/pdf",
            owner_id=user.id,
            purpose="restricted_doc",
            actor=user,
        )

    # InMemoryStorage fake
    mem = InMemoryStorage()
    obj = await mem.put(io.BytesIO(PDF_BYTES), "a.pdf", "application/pdf", owner_id=user.id)
    assert await mem.exists(obj.key)
    stream = await mem.get_stream(obj.key)
    assert stream.read() == PDF_BYTES
    assert await mem.delete(obj.key) is True


@pytest.mark.asyncio
async def test_job_queue_idempotency_retry_dead_letter_and_crash_recovery(db_session: AsyncSession):
    registry = JobHandlerRegistry()
    calls = []

    async def flaky_handler(payload: dict):
        calls.append(payload)
        if payload.get("fail"):
            raise RuntimeError("boom")

    registry.register("test.flaky", flaky_handler)

    q = JobQueue(db_session)
    # Idempotency key deduplication
    j1 = await q.enqueue("test.flaky", {"fail": True}, idempotency_key="idem-1", max_attempts=2)
    j2 = await q.enqueue("test.flaky", {"fail": True}, idempotency_key="idem-1", max_attempts=2)
    assert j1 == j2

    worker = JobWorker(session_factory=None, registry=registry)

    # Attempt 1 -> FAILED (retry scheduled)
    await worker.run_once(db_session)
    st1 = await q.status(j1)
    assert st1.status == JobStatus.FAILED
    assert st1.attempts == 1

    # Make run_at due immediately for attempt 2 -> DEAD_LETTER
    from sqlalchemy import update
    await db_session.execute(
        update(JobRecord).where(JobRecord.id == j1).values(run_at=datetime.now(timezone.utc) - timedelta(seconds=1))
    )
    await worker.run_once(db_session)
    st2 = await q.status(j1)
    assert st2.status == JobStatus.DEAD_LETTER
    assert st2.attempts == 2

    # Crash recovery: stale RUNNING job reset to PENDING
    stale_id = await q.enqueue("test.flaky", {"fail": False})
    await db_session.execute(
        update(JobRecord)
        .where(JobRecord.id == stale_id)
        .values(status=JobStatus.RUNNING, updated_at=datetime.now(timezone.utc) - timedelta(seconds=600))
    )
    recovered = await worker.recover_stale_jobs(db_session, stale_after_seconds=300)
    assert recovered >= 1
    assert (await q.status(stale_id)).status == JobStatus.PENDING

    # InlineJobQueue fake
    inline_q = InlineJobQueue(registry=registry)
    ij = await inline_q.enqueue("test.flaky", {"fail": False}, idempotency_key="inline-1")
    assert (await inline_q.status(ij)).status == JobStatus.COMPLETED
