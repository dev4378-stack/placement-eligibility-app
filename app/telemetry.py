import time
from typing import Callable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from .db import get_session
from .models import RequestLog


class TimingMiddleware(BaseHTTPMiddleware):
    """
    Measures latency and logs a RequestLog row per request.
    """

    async def dispatch(self, request: Request, call_next: Callable):
        start = time.perf_counter()
        try:
            response = await call_next(request)
            success = 1 if 200 <= response.status_code < 400 else 0
            return response
        finally:
            latency_ms = (time.perf_counter() - start) * 1000.0
            with get_session() as session:
                log = RequestLog(
                    endpoint=request.url.path,
                    latency_ms=latency_ms,
                    success=1,
                )
                session.add(log)