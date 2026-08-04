"""
AIOS Manager Service (v2.0)
Centralised task orchestration, delegation, sprint velocity tracking,
and human-in-the-loop approval management.
"""
from __future__ import annotations

import json
import uuid
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from shared.schemas import TaskInput, ExecutionResult, ApprovalRequest, LLMRequest
from shared.utils import get_logger, utc_now_iso

logger = get_logger("aios.manager")


class SprintTracker:
    """Lightweight sprint velocity tracker for Manager AI."""

    def __init__(self, sprint_name: str = "Sprint-2"):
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
    agent capability routing, priority management, and response aggregation.
    """

    def __init__(self):
        self.sprint = SprintTracker()
        self.approvals = ApprovalManager()
        self._delegation_log: List[Dict[str, Any]] = []
        self._execution_log: List[Dict[str, Any]] = []
        self.disabled_agents: set[str] = set()
        
        # Priority mapping score
        self.priority_weights = {
            "CRITICAL": 4,
            "HIGH": 3,
            "NORMAL": 2,
            "LOW": 1
        }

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
        
        self._execution_log.append({
            "task_id": result.task_id,
            "employee_id": result.employee_id,
            "employee_name": result.employee_name,
            "status": result.status,
            "output_data": result.output_data,
            "tokens_used": result.tokens_used,
            "executed_at": result.executed_at,
            "error": result.error_message,
        })

    # ── Sprint 2: Capability Router ───────────────────────────────

    def find_agent_for_action(self, action: str) -> Optional[str]:
        """Matches a requested action against all agent capabilities."""
        from agents.registry import get_roster_registry
        
        # Exact match check
        for employee_id, agent in get_roster_registry().items():
            if action in agent.get_capabilities():
                return employee_id
                
        # Substring/Fuzzy match check
        for employee_id, agent in get_roster_registry().items():
            for capability in agent.get_capabilities():
                if capability in action.lower() or action.lower() in capability:
                    return employee_id
                    
        return None

    # ── Sprint 2: Response Aggregator ─────────────────────────────

    def aggregate_responses(self, task_ids: List[str]) -> Dict[str, Any]:
        """Aggregate output parameters and KPI logs for a set of tasks."""
        aggregated_output: Dict[str, Any] = {}
        total_tokens = 0
        completed_count = 0
        failed_count = 0
        
        for tid in task_ids:
            found = False
            for entry in self._execution_log:
                if entry["task_id"] == tid:
                    found = True
                    total_tokens += entry.get("tokens_used", 0)
                    if entry["status"] == "SUCCESS":
                        completed_count += 1
                        # Merge output dictionary
                        out = entry.get("output_data", {})
                        if isinstance(out, dict):
                            aggregated_output.update(out)
                    else:
                        failed_count += 1
            if not found:
                logger.warning(f"Task '{tid}' not found in execution logs.")
                
        return {
            "aggregated_output": aggregated_output,
            "total_tokens_used": total_tokens,
            "tasks_completed": completed_count,
            "tasks_failed": failed_count,
            "timestamp": utc_now_iso()
        }

    # ── Sprint 2: Priority Execution ─────────────────────────────

    async def execute_batch_prioritized(self, tasks: List[TaskInput]) -> List[ExecutionResult]:
        """Sort tasks by priority weight and execute sequentially."""
        # Sort desc by weight score
        sorted_tasks = sorted(
            tasks,
            key=lambda t: self.priority_weights.get(t.priority, 2),
            reverse=True
        )
        
        results: List[ExecutionResult] = []
        for task in sorted_tasks:
            logger.info(f"Priority Execution: processing {task.task_id} (Priority={task.priority})")
            # Auto-route to correct agent
            employee_id = self.find_agent_for_action(task.action) or "manager_ai"
            result = await self.dispatch_task(employee_id, task.action, task.parameters, task.priority)
            results.append(result)
            
        return results

    # ── Task Parser & Intent Classifier ──────────────────────────

    async def parse_and_classify_query(self, query: str) -> Dict[str, Any]:
        from services.ai_gateway.router import gateway
        
        prompt = (
            f"Parse this request into a structured task:\n"
            f"\"\"\"{query}\"\"\"\n\n"
            f"Respond with JSON format only:\n"
            f"{{\n"
            f"  \"action\": \"the extracted command/action\",\n"
            f"  \"target_employee\": \"one of: ceo_ai, manager_ai, research_ai, youtube_ai, script_ai, thumbnail_ai, seo_ai, marketing_ai, finance_ai, sales_ai, hr_ai, customer_support_ai\",\n"
            f"  \"parameters\": {{}},\n"
            f"  \"priority\": \"LOW | NORMAL | HIGH | CRITICAL\"\n"
            f"}}"
        )
        
        system = "You are the Task Parser and Intent Classifier for AIOS Manager AI. Extract structured attributes precisely."
        
        try:
            req = LLMRequest(prompt=prompt, system_prompt=system, preferred_provider="mock")
            resp = await gateway.route(req)
            data = json.loads(resp.content)
            return {
                "action": data.get("action", "generic_task"),
                "target_employee": data.get("target_employee", "manager_ai"),
                "parameters": data.get("parameters", {}),
                "priority": data.get("priority", "NORMAL")
            }
        except Exception as e:
            logger.error(f"Failed to parse and classify query: {e}")
            return {
                "action": query,
                "target_employee": "manager_ai",
                "parameters": {},
                "priority": "NORMAL"
            }

    async def dispatch_task(self, target_employee: str, action: str, parameters: Dict[str, Any], priority: str = "NORMAL") -> ExecutionResult:
        if target_employee in self.disabled_agents:
            raise ValueError(f"Agent '{target_employee}' is currently disabled.")
            
        from agents.roster import get_agent
        
        # RAG / Semantic Search Context Injection
        try:
            from services.memory.rag_service import rag_service
            query_str = f"{action} " + " ".join(str(v) for v in parameters.values() if isinstance(v, (str, int, float)))
            query_str = query_str.replace("_", " ").replace("-", " ")
            chunks = rag_service.semantic_search(query_str, top_k=2)
            if chunks:
                parameters["context_rag_data"] = [
                    {"title": c["title"], "content": c["content"], "score": c["score"]}
                    for c in chunks
                ]
        except Exception as e:
            logger.warning(f"RAG context injection failed: {e}")

        task = TaskInput(
            task_id=f"task-{uuid.uuid4().hex[:8]}",
            action=action,
            parameters=parameters,
            priority=priority,
            requested_by="manager_ai"
        )
        
        self.delegate(task, target_employee)
        
        try:
            agent = get_agent(target_employee)
            result = await agent.execute(task)
            self.record_completion(result)
            return result
        except Exception as e:
            logger.error(f"Dispatcher failed to execute agent {target_employee}: {e}")
            fail_res = ExecutionResult(
                task_id=task.task_id,
                employee_id=target_employee,
                employee_name=target_employee.replace("_", " ").upper(),
                status="FAILED",
                output_data={},
                error_message=str(e)
            )
            self.record_completion(fail_res)
            return fail_res

    async def plan_and_execute_collaborative_task(self, query: str) -> Dict[str, Any]:
        """AI Orchestrator reasoning pipeline: plans task breakdown, routes to multiple agents, aggregates."""
        subtasks = []
        if "market" in query.lower() or "seo" in query.lower():
            subtasks = [
                {"action": "market_research", "employee": "research_ai", "params": {"query": query}},
                {"action": "seo_optimization", "employee": "seo_ai", "params": {"target": "marketing keywords"}}
            ]
        elif "video" in query.lower() or "youtube" in query.lower():
            subtasks = [
                {"action": "generate_script", "employee": "script_ai", "params": {"concept": query}},
                {"action": "create_thumbnail", "employee": "thumbnail_ai", "params": {"concept": query}}
            ]
        else:
            subtasks = [
                {"action": "collect_intelligence", "employee": "research_ai", "params": {"query": query}},
                {"action": "draft_proposal", "employee": "content_writer_ai", "params": {"context": query}}
            ]

        results = []
        task_ids = []
        for st in subtasks:
            logger.info(f"Collaborative Plan: dispatching '{st['action']}' to '{st['employee']}'")
            res = await self.dispatch_task(
                target_employee=st["employee"],
                action=st["action"],
                parameters=st["params"],
                priority="HIGH"
            )
            results.append(res)
            task_ids.append(res.task_id)

        aggregation = self.aggregate_responses(task_ids)
        
        return {
            "plan": subtasks,
            "results": [r.dict() for r in results],
            "aggregation": aggregation
        }

    def get_dashboard(self) -> Dict[str, Any]:
        return {
            "sprint_summary": self.sprint.get_summary(),
            "pending_approvals": len(self.approvals.list_pending()),
            "total_delegations": len(self._delegation_log),
            "delegation_log": self._delegation_log[-5:],
            "execution_log": self._execution_log[-10:],
            "generated_at": utc_now_iso(),
        }


# Singleton
manager_service = ManagerService()
