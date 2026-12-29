"""In-memory sliding-window API rate limiter middleware."""

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple per-client sliding-window rate limiter suitable for single-instance dev."""

    def __init__(self, app, max_requests_per_minute: int | None = None):
        super().__init__(app)
        self.limit = max_requests_per_minute or settings.RATE_LIMIT_PER_MINUTE
        self.buckets: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/api/v1/health", "/api/v1/ready", "/"):
            return await call_next(request)
        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        cutoff = now - 60.0
        bucket = self.buckets[client_ip]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "RATE_LIMITED", "message": "Too many requests. Please slow down."}},
            )
        bucket.append(now)
        return await call_next(request)
