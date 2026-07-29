"""
AIOS Manager Service (v2.0)
Centralised task orchestration, delegation, sprint velocity tracking,
and human-in-the-loop approval management.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from shared.schemas import TaskInput, ExecutionResult, ApprovalRequest
from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.manager")


class SprintTracker:
    """Lightweight sprint velocity tracker for Manager AI."""

    def __init__(self, sprint_name: str = "Sprint-1"):
        self.sprint_name = sprint_name
        self.tasks_completed: int = 0
        self.tasks_pending: int = 0
        self.tasks_blocked: int = 0
        self.velocity_points: float = 0.0

    def complete_task(self, points: float = 1.0) -> None:
        self.tasks_completed += 1
        self.velocity_points += points

    def add_pending(self, count: int = 1) -> None:
        self.tasks_pending += count

    def block(self, count: int = 1) -> None:
        self.tasks_blocked += count
        self.tasks_pending = max(0, self.tasks_pending - count)

    def get_summary(self) -> Dict[str, Any]:
        total = self.tasks_completed + self.tasks_pending + self.tasks_blocked
        completion_rate = (self.tasks_completed / total * 100) if total else 0.0
        return {
            "sprint": self.sprint_name,
            "tasks_completed": self.tasks_completed,
            "tasks_pending": self.tasks_pending,
            "tasks_blocked": self.tasks_blocked,
            "velocity_points": self.velocity_points,
            "completion_rate": round(completion_rate, 1),
        }


class ApprovalManager:
    """Manages human-in-the-loop approval queue for high-risk actions."""

    def __init__(self):
        self._queue: Dict[str, ApprovalRequest] = {}

    def submit(
        self,
        workflow_name: str,
        risk_level: str,
        description: str,
        requested_by: str,
        action_payload: Optional[Dict[str, Any]] = None,
    ) -> ApprovalRequest:
        approval_id = f"approval-{uuid.uuid4().hex[:8]}"
        req = ApprovalRequest(
            approval_id=approval_id,
            workflow_name=workflow_name,
            risk_level=risk_level,
            description=description,
            requested_by=requested_by,
            action_payload=action_payload or {},
        )
        self._queue[approval_id] = req
        logger.info(f"Approval submitted: {approval_id} | risk={risk_level} | workflow={workflow_name}")
        return req

    def approve(self, approval_id: str) -> ApprovalRequest:
        req = self._get_or_raise(approval_id)
        req.status = "APPROVED"
        logger.info(f"Approval APPROVED: {approval_id}")
        return req

    def reject(self, approval_id: str) -> ApprovalRequest:
        req = self._get_or_raise(approval_id)
        req.status = "REJECTED"
        logger.warning(f"Approval REJECTED: {approval_id}")
        return req

    def list_pending(self) -> List[ApprovalRequest]:
        return [r for r in self._queue.values() if r.status == "PENDING"]

    def _get_or_raise(self, approval_id: str) -> ApprovalRequest:
        if approval_id not in self._queue:
            raise ValueError(f"Approval '{approval_id}' not found.")
        return self._queue[approval_id]


class ManagerService:
    """
    AIOS Manager Service — Orchestrates task delegation, sprint tracking,
    and approval management across all 12 AI Employees.
    """

    def __init__(self):
        self.sprint = SprintTracker()
        self.approvals = ApprovalManager()
        self._delegation_log: List[Dict[str, Any]] = []

    def delegate(self, task: TaskInput, target_employee: str) -> Dict[str, Any]:
        """Log task delegation to a target AI Employee."""
        delegation = {
            "delegation_id": f"dlg-{uuid.uuid4().hex[:8]}",
            "task_id": task.task_id,
            "action": task.action,
            "delegated_to": target_employee,
            "priority": task.priority,
            "delegated_at": utc_now_iso(),
        }
        self._delegation_log.append(delegation)
        self.sprint.add_pending()
        logger.info(f"Task '{task.task_id}' delegated to '{target_employee}' | priority={task.priority}")
        return delegation

    def record_completion(self, result: ExecutionResult, points: float = 1.0) -> None:
        """Record a successful task completion for sprint tracking."""
        if result.status == "SUCCESS":
            self.sprint.complete_task(points)
            logger.info(f"Task '{result.task_id}' completed by '{result.employee_name}'")
        else:
            logger.warning(f"Task '{result.task_id}' status={result.status} by '{result.employee_name}'")

    def get_dashboard(self) -> Dict[str, Any]:
        """Return manager dashboard summary."""
        return {
            "sprint_summary": self.sprint.get_summary(),
            "pending_approvals": len(self.approvals.list_pending()),
            "total_delegations": len(self._delegation_log),
            "delegation_log": self._delegation_log[-5:],
            "generated_at": utc_now_iso(),
        }


# Singleton
manager_service = ManagerService()
