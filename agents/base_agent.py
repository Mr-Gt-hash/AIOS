"""
AIOS Base Agent Framework (v2.0)
Common AI employee interface, lifecycle events, health checkers,
and capability schemas.
"""
from __future__ import annotations

import time
import json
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

        # Sprint 8: Fetch private memory and conversation logs to inject context
        memory_str = ""
        history_str = ""
        try:
            from services.manager.employee_service import employee_service
            # Query last 3 memories
            mems = employee_service.list_memory(self.employee_id)
            if mems:
                memory_str = "\n[PRIVATE AGENT MEMORY]\n" + "\n".join(f"- {m.content}" for m in mems[:3])
            
            # Query last 3 history runs
            hist = employee_service.get_conversation_history(self.employee_id, limit=3)
            if hist:
                history_str = "\n[RECENT CONVERSATION HISTORY]\n" + "\n".join(
                    f"Task Action: {h.action}\nParams: {h.parameters}\nResponse: {h.response.get('summary', h.response)}"
                    for h in hist
                )
        except Exception as ex:
            logger.warning(f"Could not load agent context for {self.employee_id}: {ex}")

        base_system = system_prompt or f"You are {self.employee_name}, an AI Employee at AIOS."
        full_system = f"{base_system}\n{memory_str}\n{history_str}\n"

        req = LLMRequest(
            prompt=prompt,
            system_prompt=full_system,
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
        """Route to appropriate capability, check active tool calls, log runs."""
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

            # Sprint 8: Check for dynamic Tool-Calling Requests
            # If the response requests a tool call (like {"tool_calls": [{"name": "search", "parameters": {"query": "..."}}]})
            tool_calls = output.get("tool_calls")
            if isinstance(tool_calls, list) and len(tool_calls) > 0:
                from agents.tools import execute_tool
                for tc in tool_calls:
                    t_name = tc.get("name")
                    t_params = tc.get("parameters", {})
                    logger.info(f"Agent '{self.employee_id}' triggering active tool call: {t_name}")
                    
                    # Run tool
                    tool_res = execute_tool(t_name, t_params)
                    
                    # Feed tool output back to agent using a follow-up completion prompt
                    prompt = f"Tool '{t_name}' returned: {tool_res}\nBased on this tool result, finalize output for task action '{action}'."
                    raw_final = await self._llm(prompt)
                    try:
                        final_data = json.loads(raw_final)
                    except Exception:
                        final_data = {"summary": raw_final}
                    
                    # Update output with final data and tool execution proof
                    output.update(final_data)
                    output["tool_execution_log"] = {
                        "tool": t_name,
                        "parameters": t_params,
                        "result": tool_res
                    }

            # Log run to SQLite conversation logs
            try:
                from services.manager.employee_service import employee_service
                employee_service.log_conversation(
                    employee_id=self.employee_id,
                    task_id=task.task_id,
                    action=action,
                    parameters=task.parameters,
                    response=output
                )
            except Exception as ex:
                logger.error(f"Failed to log task run in conversation history: {ex}")

            return self._make_result(task, output)
            
        raise NotImplementedError(f"Handler '{handler_name}' is not implemented on agent '{self.employee_id}'")
