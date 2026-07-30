"""
AIOS Base Agent Framework (v2.0)
Common AI employee interface, lifecycle events, health checkers,
and capability schemas.
"""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional
from shared.schemas import TaskInput, ExecutionResult, EmployeeKPI, LLMRequest, LLMResponse
from shared.utils import get_logger

logger = get_logger("aios.agents.base")


class BaseAgent:
    """Standardized base interface for all AIOS AI Employees."""

    employee_id: str = "base"
    employee_name: str = "Base Agent"
    department: str = "Core"
    specialization: str = ""
    personality_traits: List[str] = []
    kpi_targets: Dict[str, float] = {}

    def __init__(self):
        self._gateway: Optional[Any] = None
        self._initialized: bool = False
        self.capabilities: Dict[str, Dict[str, Any]] = {}
        
        # Auto-register smoke_test capability
        self.register_capability(
            action="smoke_test",
            description="Pings the agent for diagnostic checks.",
            parameters_schema={}
        )

    def initialize(self) -> None:
        """Lifecycle hook: Setup resources, caches, templates."""
        self._initialized = True
        logger.info(f"Agent '{self.employee_id}' initialized.")

    def shutdown(self) -> None:
        """Lifecycle hook: Release connections, cleanup."""
        self._initialized = False
        logger.info(f"Agent '{self.employee_id}' shut down.")

    def attach_gateway(self, gateway: Any) -> None:
        self._gateway = gateway

    def register_capability(self, action: str, description: str, parameters_schema: Dict[str, Any]) -> None:
        """Register a specific capabilities schema for intent matching."""
        self.capabilities[action] = {
            "description": description,
            "parameters": parameters_schema
        }

    def get_capabilities(self) -> Dict[str, Dict[str, Any]]:
        """Return capabilities registry for this employee."""
        return self.capabilities

    def get_profile(self) -> Dict[str, Any]:
        """Return profile structure including targets and description metadata."""
        return {
            "employee_id": self.employee_id,
            "employee_name": self.employee_name,
            "department": self.department,
            "specialization": self.specialization,
            "personality_traits": self.personality_traits,
            "kpi_targets": self.kpi_targets,
        }

    async def check_health(self) -> Dict[str, Any]:
        """Perform diagnostics and LLM latency testing."""
        if not self._initialized:
            return {"status": "uninitialized", "healthy": False}
            
        t0 = time.monotonic()
        try:
            # Quick ping probe to AI Gateway
            await self._llm(prompt="PING", system_prompt="RESPOND ONLY WITH PONG")
            latency = round((time.monotonic() - t0) * 1000, 2)
            return {
                "status": "active",
                "healthy": True,
                "latency_ms": latency,
                "employee_id": self.employee_id
            }
        except Exception as e:
            return {
                "status": "degraded",
                "healthy": False,
                "error": str(e),
                "employee_id": self.employee_id
            }

    async def handle_smoke_test(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Diagnostic handle for smoke testing."""
        return {
            "status": "success",
            "message": f"Agent {self.employee_name} is active and ready."
        }

    async def _llm(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if self._gateway is None:
            from services.ai_gateway.router import gateway as default_gateway
            self._gateway = default_gateway

        req = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt or f"You are {self.employee_name}, an AI Employee at AIOS.",
            requester_id=self.employee_id,
        )
        response: LLMResponse = await self._gateway.route(req)
        return response.content

    def _make_result(self, task: TaskInput, output: Dict[str, Any], status: str = "SUCCESS") -> ExecutionResult:
        kpis = [EmployeeKPI(name=k, value=output.get(k, 0.0), target=v)
                for k, v in self.kpi_targets.items() if k in output]
        return ExecutionResult(
            task_id=task.task_id,
            employee_id=self.employee_id,
            employee_name=self.employee_name,
            status=status,
            output_data=output,
            kpis=kpis,
        )

    async def execute(self, task: TaskInput) -> ExecutionResult:
        """Route to appropriate capability or raise error."""
        if not self._initialized:
            self.initialize()
            
        action = task.action
        if action not in self.capabilities:
            # Check compatibility: if the action matches a registered capability partially, route it
            matched_action = None
            for cap in self.capabilities:
                if cap in action.lower() or action.lower() in cap:
                    matched_action = cap
                    break
            if not matched_action:
                raise ValueError(f"Agent '{self.employee_id}' has no capability for action '{action}'")
            action = matched_action

        handler_name = f"handle_{action}"
        if hasattr(self, handler_name):
            handler = getattr(self, handler_name)
            output = await handler(task.parameters, task.context)
            return self._make_result(task, output)
            
        raise NotImplementedError(f"Handler '{handler_name}' is not implemented on agent '{self.employee_id}'")
