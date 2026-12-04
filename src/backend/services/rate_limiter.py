import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

# client key -> deque of request timestamps within the current window
_requests: dict[str, deque[float]] = defaultdict(deque)
_lock = threading.Lock()


def rate_limit(max_requests: int, window_seconds: int):
    """FastAPI dependency limiting requests per client IP to max_requests per window."""

    async def dependency(request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        with _lock:
            timestamps = _requests[client]
            while timestamps and now - timestamps[0] >= window_seconds:
                timestamps.popleft()
            if len(timestamps) >= max_requests:
                retry_after = int(window_seconds - (now - timestamps[0])) + 1
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Too many requests. Try again in {retry_after} seconds.",
                    headers={"Retry-After": str(retry_after)},
                )
            timestamps.append(now)

    return dependency
