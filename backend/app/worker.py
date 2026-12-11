"""Background worker process entrypoint for WardWise 2.0."""

import asyncio
import logging
import signal

from backend.app.core.config import settings
from backend.app.db.session import AsyncSessionLocal
from backend.app.services.job_queue import JobWorker, job_handler_registry
from backend.app.services.storage_service import StorageService

logger = logging.getLogger("wardwise.worker")


async def _cleanup_orphaned_uploads_handler(payload: dict) -> int:
    older_than_hours = payload.get("older_than_hours", 24)
    async with AsyncSessionLocal() as db:
        svc = StorageService(db=db)
        deleted = await svc.cleanup_orphaned_uploads(older_than_hours=older_than_hours)
        await db.commit()
        return deleted


def register_core_handlers() -> None:
    from backend.app.modules.notices.jobs import register_notice_jobs_and_policies
    from backend.app.modules.grievances.api import register_grievance_storage_policy

    job_handler_registry.register("storage.cleanup_orphaned_uploads", _cleanup_orphaned_uploads_handler)
    register_notice_jobs_and_policies()
    register_grievance_storage_policy()


async def main() -> None:
    register_core_handlers()
    worker = JobWorker(
        session_factory=AsyncSessionLocal,
        registry=job_handler_registry,
        poll_interval=settings.JOB_WORKER_POLL_INTERVAL,
    )

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, worker.shutdown)
        except NotImplementedError:
            # Windows event loop does not support add_signal_handler
            pass

    logger.info("Starting WardWise background job worker...")
    await worker.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
