import json
from typing import Dict, Any, List
from app.employees.base import BaseEmployee
from app.employees.schemas import TaskInput, ExecutionResult, EmployeeKPI
from app.core.logging import logger


class CEOAI(BaseEmployee):
    """
    CEO AI (Employee #1)
    Strategic orchestrator & executive decision maker of AIOS.
    """

    @property
    def employee_id(self) -> str:
        return "emp-01-ceo"

    @property
    def name(self) -> str:
        return "CEO AI"

    @property
    def purpose(self) -> str:
        return "Strategic business orchestration, cross-department task delegation, and executive briefing synthesis."

    @property
    def responsibilities(self) -> List[str]:
        return [
            "Synthesize daily operations into executive briefings",
            "Decompose high-level objectives into sub-employee tasks",
            "Perform risk assessments on automated workflows",
            "Maintain overall AIOS operational vision & enterprise KPIs",
        ]

    @property
    def prompt_filename(self) -> str:
        return "ceo_ai_v1.txt"

    def calculate_kpis(self, execution_data: Dict[str, Any]) -> List[EmployeeKPI]:
        kpis_data = execution_data.get("kpis_calculated", {})
        return [
            EmployeeKPI(
                name="System Health Score",
                value=float(kpis_data.get("system_health", 99.5)),
                target=99.9,
                unit="%",
            ),
            EmployeeKPI(
                name="Task Completion Rate",
                value=float(kpis_data.get("task_completion_rate", 94.0)),
                target=95.0,
                unit="%",
            ),
            EmployeeKPI(
                name="Active AI Employees",
                value=float(kpis_data.get("active_ai_employees", 12)),
                target=12,
                unit="units",
            ),
        ]

    async def execute_task(self, task_input: TaskInput) -> ExecutionResult:
        logger.info(
            f"Executing CEO AI task: {task_input.action} (Task ID: {task_input.task_id})",
            extra={"employee_id": self.employee_id, "task_id": task_input.task_id},
        )

        system_prompt = self.load_prompt_template()
        user_prompt = (
            f"Action: {task_input.action}\n"
            f"Parameters: {json.dumps(task_input.parameters)}\n"
            f"Context: {json.dumps(task_input.context)}"
        )

        try:
            llm_res = await self.router.generate(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=0.3,  # Lower temperature for strategic precision
            )

            # Try parsing structured output
            try:
                output_json = json.loads(llm_res.content)
            except json.JSONDecodeError:
                output_json = {
                    "executive_summary": llm_res.content,
                    "key_decisions": ["Processed un-structured output"],
                    "delegated_tasks": [],
                    "risk_assessment": {"risk_level": "LOW", "mitigation_plan": "None required"},
                    "kpis_calculated": {"system_health": 99.0, "task_completion_rate": 90.0, "active_ai_employees": 12},
                }

            kpis = self.calculate_kpis(output_json)

            # Determine risk check
            risk_level = output_json.get("risk_assessment", {}).get("risk_level", "LOW")
            status = "PENDING_APPROVAL" if risk_level in ["HIGH", "CRITICAL"] else "SUCCESS"

            return ExecutionResult(
                task_id=task_input.task_id,
                employee_id=self.employee_id,
                employee_name=self.name,
                status=status,
                output_data=output_json,
                kpis=kpis,
                tokens_used=llm_res.tokens_used or 0,
            )

        except Exception as e:
            logger.error(f"CEO AI execution failed: {str(e)}", extra={"employee_id": self.employee_id, "task_id": task_input.task_id})
            return ExecutionResult(
                task_id=task_input.task_id,
                employee_id=self.employee_id,
                employee_name=self.name,
                status="FAILED",
                output_data={},
                error_message=str(e),
            )
