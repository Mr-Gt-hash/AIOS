import pytest
import time
import sys
import os
import asyncio

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from shared.cache import performance_cache
from shared.rate_limiter import RateLimiter
from services.manager.scheduler import background_scheduler
from shared.schemas import LLMRequest, LLMResponse


def test_performance_cache_kv_and_ttl():
    performance_cache.clear()
    
    # Check miss
    val = performance_cache.get("key1")
    assert val is None
    assert performance_cache.misses == 1
    
    # Store key
    performance_cache.set("key1", "data-cached", ttl_seconds=2)
    
    # Fetch hit
    val2 = performance_cache.get("key1")
    assert val2 == "data-cached"
    assert performance_cache.hits == 1
    
    # Wait for expiration
    time.sleep(2.1)
    val3 = performance_cache.get("key1")
    assert val3 is None
    assert performance_cache.misses == 2


def test_rate_limiter_window_counts():
    # Instantiate custom limiter for test (limit to 3 requests per 2 seconds)
    limiter = RateLimiter(requests_limit=3, window_seconds=2)
    
    ip = "192.168.1.1"
    
    # 3 allowed
    assert limiter.is_rate_limited(ip) is False
    assert limiter.is_rate_limited(ip) is False
    assert limiter.is_rate_limited(ip) is False
    
    # 4th rate limited
    assert limiter.is_rate_limited(ip) is True
    
    # Wait to reset window
    time.sleep(2.1)
    assert limiter.is_rate_limited(ip) is False


@pytest.mark.asyncio
async def test_background_scheduler_delayed_jobs():
    background_scheduler.start()
    try:
        # Schedule job to run in 1s
        job_id = await background_scheduler.schedule_job(
            target_employee="finance_ai",
            action="smoke_test",
            parameters={},
            delay_seconds=1,
            priority="HIGH"
        )
        
        # Verify job is registered in queue list
        jobs = await background_scheduler.list_jobs()
        assert len(jobs) == 1
        assert jobs[0]["job_id"] == job_id
        
        # Wait for dispatch (allow 1.5s)
        await asyncio.sleep(1.8)
        
        # Job should be executed and removed from queue
        jobs_after = await background_scheduler.list_jobs()
        assert len(jobs_after) == 0
    finally:
        await background_scheduler.stop()
