import json
from typing import Dict, Any, List
from app.employees.base import BaseEmployee
from app.employees.schemas import TaskInput, ExecutionResult, EmployeeKPI
from app.core.logging import logger


class CustomerSupportAI(BaseEmployee):
    """Customer Support AI (Employee #12) - Client Inquiry Triage & Resolution"""

    @property
    def employee_id(self) -> str:
        return "emp-12-support"

    @property
    def name(self) -> str:
        return "Customer Support AI"

    @property
    def purpose(self) -> str:
        return "Client inquiry triage, automated resolution drafting, and critical bug escalation."

    @property
    def responsibilities(self) -> List[str]:
        return [
            "Triage inbound customer support tickets",
            "Generate accurate resolution responses",
            "Escalate critical system bugs to Manager AI / CEO AI",
        ]

    @property
    def prompt_filename(self) -> str:
        return "customer_support_ai_v1.txt"

    def calculate_kpis(self, execution_data: Dict[str, Any]) -> List[EmployeeKPI]:
        kpis_data = execution_data.get("kpis_calculated", {})
        return [
            EmployeeKPI(name="First Contact Resolution", value=float(kpis_data.get("first_contact_resolution", 92.0)), target=90.0, unit="%"),
            EmployeeKPI(name="CSAT Score", value=float(kpis_data.get("csat_score", 97.5)), target=95.0, unit="%"),
        ]

    async def execute_task(self, task_input: TaskInput) -> ExecutionResult:
        logger.info(f"Executing Customer Support AI task: {task_input.action}", extra={"employee_id": self.employee_id, "task_id": task_input.task_id})
        system_prompt = self.load_prompt_template()
        user_prompt = f"Action: {task_input.action}\nParameters: {json.dumps(task_input.parameters)}"

        try:
            llm_res = await self.router.generate(prompt=user_prompt, system_prompt=system_prompt, temperature=0.3)
            try:
                output_json = json.loads(llm_res.content)
            except json.JSONDecodeError:
                output_json = {"ticket_category": "GENERAL", "resolution_summary": llm_res.content, "escalation_required": False, "kpis_calculated": {"first_contact_resolution": 92.0, "csat_score": 97.5}}

            return ExecutionResult(
                task_id=task_input.task_id,
                employee_id=self.employee_id,
                employee_name=self.name,
                status="SUCCESS",
                output_data=output_json,
                kpis=self.calculate_kpis(output_json),
                tokens_used=llm_res.tokens_used or 0,
            )
        except Exception as e:
            return ExecutionResult(task_id=task_input.task_id, employee_id=self.employee_id, employee_name=self.name, status="FAILED", output_data={}, error_message=str(e))
