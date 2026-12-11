import logging
from typing import Callable, Any
from fastapi import BackgroundTasks

logger = logging.getLogger("wardwise.background")


class BackgroundJobService:
    @staticmethod
    def enqueue(background_tasks: BackgroundTasks, func: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        """Enqueue background task safely."""
        background_tasks.add_task(BackgroundJobService._wrapper, func, *args, **kwargs)

    @staticmethod
    async def _wrapper(func: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        try:
            res = func(*args, **kwargs)
            if hasattr(res, "__await__"):
                await res
        except Exception as e:
            logger.error(f"Error executing background task {func.__name__}: {str(e)}", exc_info=True)


background_jobs = BackgroundJobService()
