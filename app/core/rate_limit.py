"""Tiny in-memory per-user rate limiter for the expensive AI endpoints.

Single-process only (fine for one uvicorn worker). With several workers or
instances, move this to Redis. It exists so one user cannot saturate Ollama.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import Depends

from app.api.v1.deps import get_current_user_id
from app.core.config import get_settings
from app.core.exceptions import AppError


class RateLimitedError(AppError):
    status_code = 429
    code = "RATE_LIMITED"


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window: float = 60.0) -> float | None:
        """Record a hit. Return None if allowed, else seconds to wait."""
        if limit <= 0:
            return None
        now = time.monotonic()
        q = self._hits[key]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return max(0.0, window - (now - q[0]))
        q.append(now)
        return None

    def reset(self) -> None:
        self._hits.clear()


limiter = SlidingWindowLimiter()


async def ai_rate_limit(user_id: str = Depends(get_current_user_id)) -> None:
    wait = limiter.check(user_id, get_settings().ai_rate_limit_per_minute)
    if wait is not None:
        raise RateLimitedError(
            f"Too many requests. Try again in {int(wait) + 1}s."
        )
