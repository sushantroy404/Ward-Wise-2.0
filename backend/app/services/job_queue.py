"""DB-backed JobQueue, Worker with Retries & Dead-letter, Handler Registry, and Test Fake (Contract v1)."""

import asyncio
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.job_record import JobRecord, JobStatus

logger = logging.getLogger("wardwise.jobs")

JobHandler = Callable[[Dict[str, Any]], Awaitable[Any]]


class JobHandlerRegistry:
    """Central registry where P2 (reminders/notifications) and P3 (OCR/extraction) register handlers."""

    def __init__(self) -> None:
        self._handlers: Dict[str, JobHandler] = {}

    def register(self, name: str, handler: JobHandler) -> None:
        self._handlers[name] = handler

    def get(self, name: str) -> Optional[JobHandler]:
        return self._handlers.get(name)

    def list_handlers(self) -> List[str]:
        return list(self._handlers.keys())


job_handler_registry = JobHandlerRegistry()


@dataclass
class JobStatusInfo:
    id: str
    name: str
    status: JobStatus
    attempts: int
    max_attempts: int
    last_error: Optional[str] = None
    request_id: Optional[str] = None


class JobQueue:
    """DB-backed outbox JobQueue supporting idempotency keys, delays, and cancellation."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def enqueue(
        self,
        name: str,
        payload: Optional[Dict[str, Any]] = None,
        *,
        idempotency_key: Optional[str] = None,
        delay: int = 0,
        max_attempts: int = 3,
        request_id: Optional[str] = None,
    ) -> str:
        if idempotency_key:
            existing = await self.db.execute(
                select(JobRecord).where(JobRecord.idempotency_key == idempotency_key)
            )
            row = existing.scalar_one_or_none()
            if row:
                return row.id

        run_at = datetime.now(timezone.utc) + timedelta(seconds=max(0, delay))
        job = JobRecord(
            id=str(uuid.uuid4()),
            name=name,
            payload=payload or {},
            status=JobStatus.PENDING,
            idempotency_key=idempotency_key,
            attempts=0,
            max_attempts=max_attempts,
            run_at=run_at,
            request_id=request_id,
        )
        self.db.add(job)
        await self.db.flush()
        logger.info(
            "job.enqueued",
            extra={"job_id": job.id, "job_name": name, "request_id": request_id},
        )
        return job.id

    async def status(self, job_id: str) -> Optional[JobStatusInfo]:
        res = await self.db.execute(select(JobRecord).where(JobRecord.id == job_id))
        job = res.scalar_one_or_none()
        if not job:
            return None
        return JobStatusInfo(
            id=job.id,
            name=job.name,
            status=job.status,
            attempts=job.attempts,
            max_attempts=job.max_attempts,
            last_error=job.last_error,
            request_id=job.request_id,
        )

    async def cancel(self, job_id: str) -> bool:
        res = await self.db.execute(select(JobRecord).where(JobRecord.id == job_id))
        job = res.scalar_one_or_none()
        if not job or job.status not in {JobStatus.PENDING, JobStatus.FAILED}:
            return False
        job.status = JobStatus.CANCELLED
        await self.db.flush()
        return True


class JobWorker:
    """Background worker executing queued jobs with exponential backoff, dead-lettering, and crash recovery."""

    def __init__(
        self,
        session_factory: Any,
        registry: JobHandlerRegistry = job_handler_registry,
        poll_interval: float = 1.0,
    ) -> None:
        self.session_factory = session_factory
        self.registry = registry
        self.poll_interval = poll_interval
        self._running = False
        self._last_heartbeat: Optional[datetime] = None

    def shutdown(self) -> None:
        self._running = False

    def health_check(self) -> Dict[str, Any]:
        return {
            "running": self._running,
            "last_heartbeat": self._last_heartbeat.isoformat() if self._last_heartbeat else None,
            "registered_handlers": self.registry.list_handlers(),
        }

    async def recover_stale_jobs(self, db: AsyncSession, stale_after_seconds: int = 300) -> int:
        """Reset RUNNING jobs that crashed mid-execution back to PENDING."""
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=stale_after_seconds)
        stmt = select(JobRecord).where(
            JobRecord.status == JobStatus.RUNNING,
            JobRecord.updated_at < cutoff,
        )
        res = await db.execute(stmt)
        recovered = 0
        for job in res.scalars().all():
            job.status = JobStatus.PENDING
            job.last_error = "Recovered from stale/crashed worker"
            recovered += 1
        await db.flush()
        return recovered

    async def run_once(self, db: AsyncSession, batch_size: int = 10) -> int:
        """Process up to batch_size due jobs."""
        self._last_heartbeat = datetime.now(timezone.utc)
        now = datetime.now(timezone.utc)
        stmt = (
            select(JobRecord)
            .where(
                JobRecord.status.in_([JobStatus.PENDING, JobStatus.FAILED]),
                JobRecord.run_at <= now,
            )
            .order_by(JobRecord.run_at.asc(), JobRecord.created_at.asc())
            .limit(batch_size)
        )
        res = await db.execute(stmt)
        jobs = res.scalars().all()

        processed = 0
        for job in jobs:
            job.status = JobStatus.RUNNING
            job.attempts += 1
            await db.flush()

            handler = self.registry.get(job.name)
            if not handler:
                job.last_error = f"No handler registered for '{job.name}'"
                job.status = JobStatus.DEAD_LETTER
                await db.flush()
                processed += 1
                continue

            try:
                await handler(job.payload)
                job.status = JobStatus.COMPLETED
                job.completed_at = datetime.now(timezone.utc)
                job.last_error = None
                logger.info(
                    "job.completed",
                    extra={"job_id": job.id, "job_name": job.name, "request_id": job.request_id},
                )
            except Exception as exc:
                job.last_error = str(exc)
                if job.attempts >= job.max_attempts:
                    job.status = JobStatus.DEAD_LETTER
                    logger.error(
                        "job.dead_letter",
                        extra={
                            "job_id": job.id,
                            "job_name": job.name,
                            "request_id": job.request_id,
                            "error": str(exc),
                        },
                    )
                else:
                    backoff = 2 ** job.attempts
                    job.status = JobStatus.FAILED
                    job.run_at = datetime.now(timezone.utc) + timedelta(seconds=backoff)
                    logger.warning(
                        "job.retry_scheduled",
                        extra={
                            "job_id": job.id,
                            "job_name": job.name,
                            "request_id": job.request_id,
                            "attempt": job.attempts,
                            "backoff_seconds": backoff,
                        },
                    )
            await db.flush()
            processed += 1
        return processed

    async def run_forever(self) -> None:
        self._running = True
        while self._running:
            try:
                async with self.session_factory() as db:
                    await self.recover_stale_jobs(db)
                    await self.run_once(db)
                    await db.commit()
            except Exception as exc:
                logger.error(f"Worker loop error: {exc}", exc_info=True)
            await asyncio.sleep(self.poll_interval)


class InlineJobQueue:
    """In-memory / inline JobQueue fake for unit/integration tests."""

    def __init__(self, registry: Optional[JobHandlerRegistry] = None, execute_inline: bool = True) -> None:
        self.registry = registry or job_handler_registry
        self.execute_inline = execute_inline
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self._idempotency: Dict[str, str] = {}

    async def enqueue(
        self,
        name: str,
        payload: Optional[Dict[str, Any]] = None,
        *,
        idempotency_key: Optional[str] = None,
        delay: int = 0,
        max_attempts: int = 3,
        request_id: Optional[str] = None,
    ) -> str:
        if idempotency_key and idempotency_key in self._idempotency:
            return self._idempotency[idempotency_key]

        job_id = str(uuid.uuid4())
        record = {
            "id": job_id,
            "name": name,
            "payload": payload or {},
            "status": JobStatus.PENDING,
            "attempts": 0,
            "max_attempts": max_attempts,
            "last_error": None,
            "request_id": request_id,
        }
        self.jobs[job_id] = record
        if idempotency_key:
            self._idempotency[idempotency_key] = job_id

        if self.execute_inline and delay == 0:
            handler = self.registry.get(name)
            if handler:
                record["attempts"] += 1
                try:
                    await handler(record["payload"])
                    record["status"] = JobStatus.COMPLETED
                except Exception as exc:
                    record["last_error"] = str(exc)
                    record["status"] = JobStatus.DEAD_LETTER
        return job_id

    async def status(self, job_id: str) -> Optional[JobStatusInfo]:
        rec = self.jobs.get(job_id)
        if not rec:
            return None
        return JobStatusInfo(
            id=rec["id"],
            name=rec["name"],
            status=rec["status"],
            attempts=rec["attempts"],
            max_attempts=rec["max_attempts"],
            last_error=rec["last_error"],
            request_id=rec["request_id"],
        )

    async def cancel(self, job_id: str) -> bool:
        rec = self.jobs.get(job_id)
        if not rec or rec["status"] != JobStatus.PENDING:
            return False
        rec["status"] = JobStatus.CANCELLED
        return True
