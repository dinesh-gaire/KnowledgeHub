import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request

from app.core.config import settings
from app.core.exceptions import error_response

WINDOW_SECONDS = 60


def register_rate_limit(app: FastAPI) -> None:
    """Limit how often one client can change data or call the model.

    Counts are kept in memory, which is enough for a single app process.
    """
    hits: dict[str, deque[float]] = defaultdict(deque)

    @app.middleware("http")
    async def rate_limit(request: Request, call_next):
        limit = settings.rate_limit_per_minute
        is_write = request.method not in ("GET", "HEAD", "OPTIONS")
        if limit and is_write and request.url.path.startswith("/api/"):
            now = time.monotonic()
            recent = hits[request.client.host if request.client else "unknown"]
            while recent and now - recent[0] > WINDOW_SECONDS:
                recent.popleft()
            if len(recent) >= limit:
                return error_response("Too many requests. Wait a minute.", 429)
            recent.append(now)
        return await call_next(request)