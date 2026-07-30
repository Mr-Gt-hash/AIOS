"""
AIOS Background Task Scheduler (v2.0)
Schedules delayed tasks, priority queues, and simulated cron workflows.
"""
from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, Dict, List, Optional
from shared.schemas import TaskInput
from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.manager.scheduler")


class ScheduledJob:
    """A scheduled background execution job definition."""

    def __init__(
        self,
        job_id: str,
        target_employee: str,
        action: str,
        parameters: Dict[str, Any],
        priority: str,
        run_at: float,
        interval_seconds: Optional[int] = None
    ):
        self.job_id = job_id
        self.target_employee = target_employee
        self.action = action
        self.parameters = parameters
        self.priority = priority
        self.run_at = run_at
        self.interval_seconds = interval_seconds


class BackgroundScheduler:
    """Intelligent schedule queue worker executing tasks asynchronously."""

    def __init__(self):
        self._jobs: List[ScheduledJob] = []
        self._loop_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self.is_running = False

    def start(self) -> None:
        """Start the background scheduler task loop."""
        if self.is_running:
            return
        self.is_running = True
        self._loop_task = asyncio.create_task(self._run_loop())
        logger.info("Background Task Scheduler started.")

    async def stop(self) -> None:
        """Gracefully shutdown scheduler."""
        self.is_running = False
        if self._loop_task:
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                pass
        logger.info("Background Task Scheduler stopped.")

    async def schedule_job(
        self,
        target_employee: str,
        action: str,
        parameters: Dict[str, Any],
        delay_seconds: int = 0,
        interval_seconds: Optional[int] = None,
        priority: str = "NORMAL"
    ) -> str:
        """Insert a scheduled background job into the priority list."""
        job_id = f"job-{uuid.uuid4().hex[:8]}"
        run_at = time.time() + delay_seconds
        
        job = ScheduledJob(
            job_id=job_id,
            target_employee=target_employee,
            action=action,
            parameters=parameters,
            priority=priority,
            run_at=run_at,
            interval_seconds=interval_seconds
        )
        
        async with self._lock:
            self._jobs.append(job)
            # Sort jobs by run_at ascending
            self._jobs.sort(key=lambda j: j.run_at)
            
        logger.info(f"Scheduled job {job_id} for agent '{target_employee}' to run in {delay_seconds}s (interval={interval_seconds}s).")
        return job_id

    async def list_jobs(self) -> List[Dict[str, Any]]:
        """Return details of all pending jobs."""
        async with self._lock:
            return [
                {
                    "job_id": j.job_id,
                    "target_employee": j.target_employee,
                    "action": j.action,
                    "priority": j.priority,
                    "run_at_iso": utc_now_iso(),  # Simple approximation
                    "interval_seconds": j.interval_seconds
                }
                for j in self._jobs
            ]

    async def _run_loop(self) -> None:
        """Main background loop checking and executing pending jobs."""
        from services.manager.orchestrator import manager_service
        
        while self.is_running:
            try:
                now = time.time()
                to_execute: List[ScheduledJob] = []
                
                async with self._lock:
                    # Collect all jobs whose run_at <= now
                    remaining = []
                    for job in self._jobs:
                        if job.run_at <= now:
                            to_execute.append(job)
                        else:
                            remaining.append(job)
                    self._jobs = remaining

                # Execute jobs
                for job in to_execute:
                    logger.info(f"Scheduler dispatching job {job.job_id} | Agent: {job.target_employee} | Action: {job.action}")
                    
                    # Run task via manager orchestrator in a non-blocking background context
                    asyncio.create_task(
                        manager_service.dispatch_task(
                            target_employee=job.target_employee,
                            action=job.action,
                            parameters=job.parameters,
                            priority=job.priority
                        )
                    )
                    
                    # If recurring interval job, reschedule
                    if job.interval_seconds is not None:
                        await self.schedule_job(
                            target_employee=job.target_employee,
                            action=job.action,
                            parameters=job.parameters,
                            delay_seconds=job.interval_seconds,
                            interval_seconds=job.interval_seconds,
                            priority=job.priority
                        )

            except Exception as e:
                logger.error(f"Scheduler loop error: {e}")
                
            await asyncio.sleep(1.0)


# Singleton scheduler instance
background_scheduler = BackgroundScheduler()
