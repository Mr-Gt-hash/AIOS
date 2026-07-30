"""
AIOS Performance Caching Layer (v2.0)
Thread-safe in-memory key-value store with TTL key eviction.
"""
from __future__ import annotations

import time
import threading
from typing import Any, Dict, Optional, Tuple
from shared.utils import get_logger

logger = get_logger("aios.performance.cache")


class InMemoryCache:
    """Synchronized key-value storage with automatic expiration."""

    def __init__(self):
        self._store: Dict[str, Tuple[Any, float]] = {}
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        """Store value mapped to key with expiration threshold."""
        expiry = time.time() + ttl_seconds
        with self._lock:
            self._store[key] = (value, expiry)
        logger.debug(f"Cache key stored: '{key}' (TTL: {ttl_seconds}s)")

    def get(self, key: str) -> Optional[Any]:
        """Fetch active value or evict if expired."""
        now = time.time()
        with self._lock:
            if key not in self._store:
                self.misses += 1
                return None
                
            value, expiry = self._store[key]
            if now > expiry:
                # Evict expired key
                del self._store[key]
                self.misses += 1
                logger.debug(f"Cache key expired and evicted: '{key}'")
                return None
                
            self.hits += 1
            logger.debug(f"Cache hit: '{key}'")
            return value

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self.hits = 0
            self.misses = 0


# Singleton global cache instance
performance_cache = InMemoryCache()
