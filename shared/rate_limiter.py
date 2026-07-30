"""
AIOS Rate Limiting Middleware (v2.0)
Tracks client IPs using sliding window lists.
"""
from __future__ import annotations

import time
from typing import Dict, List
from fastapi import HTTPException, Request, status
from shared.utils import get_logger

logger = get_logger("aios.security.rate_limiter")


class RateLimiter:
    """Sliding window request tracker limiting IP throughput."""

    def __init__(self, requests_limit: int = 60, window_seconds: int = 60):
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds
        self._history: Dict[str, List[float]] = {}

    def is_rate_limited(self, client_ip: str) -> bool:
        """Check if target IP exceeded allowed throughput window."""
        now = time.time()
        if client_ip not in self._history:
            self._history[client_ip] = [now]
            return False

        # Filter timestamps outside the sliding window
        self._history[client_ip] = [
            t for t in self._history[client_ip]
            if now - t < self.window_seconds
        ]

        if len(self._history[client_ip]) >= self.requests_limit:
            logger.warning(f"Rate Limit triggered for IP: {client_ip} (Requests: {len(self._history[client_ip])})")
            return True

        self._history[client_ip].append(now)
        return False

    async def __call__(self, request: Request):
        client_ip = request.client.host if request.client else "unknown_ip"
        
        # Bypass rate limiter if debug/test mode or client is internal local webhook
        if client_ip in ("127.0.0.1", "localhost", "testclient"):
            return

        if self.is_rate_limited(client_ip):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too Many Requests. Rate limit exceeded. Please wait before retrying."
            )


# Default instanced rate limiter allowing max 60 requests per minute
api_rate_limiter = RateLimiter(requests_limit=60, window_seconds=60)
