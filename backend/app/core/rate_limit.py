import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock

from fastapi import HTTPException, Request, status

from backend.app.core.config import settings


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def rate_limit(
    *,
    max_requests: int | None = None,
    window_seconds: int | None = None,
) -> Callable[[Request], None]:
    """FastAPI dependency enforcing per-IP, per-route rate limits."""

    def _dependency(request: Request) -> None:
        if not getattr(settings, "RATE_LIMIT_ENABLED", True):
            return

        limit = (
            max_requests
            if max_requests is not None
            else getattr(settings, "AUTH_RATE_LIMIT_MAX_REQUESTS", 10)
        )
        window = (
            window_seconds
            if window_seconds is not None
            else getattr(settings, "AUTH_RATE_LIMIT_WINDOW_SECONDS", 60)
        )

        client_host = request.client.host if request.client else "unknown"
        key = f"{client_host}:{request.url.path}"
        allowed, retry_after = rate_limiter.check(key, limit, window)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency
