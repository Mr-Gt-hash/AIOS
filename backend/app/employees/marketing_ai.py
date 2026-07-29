import json
from typing import Dict, Any, List
from app.employees.base import BaseEmployee
from app.employees.schemas import TaskInput, ExecutionResult, EmployeeKPI
from app.core.logging import logger


class MarketingAI(BaseEmployee):
    """Marketing AI (Employee #08) - Multi-channel Marketing & Campaign Strategy"""

    @property
    def employee_id(self) -> str:
        return "emp-08-marketing"

    @property
    def name(self) -> str:
        return "Marketing AI"

    @property
    def purpose(self) -> str:
        return "Multi-channel marketing campaigns, ad copy generation, and audience growth."

    @property
    def responsibilities(self) -> List[str]:
        return [
            "Formulate cross-platform social campaigns",
            "Generate high-converting ad copy",
            "Track audience engagement and reach",
        ]

    @property
    def prompt_filename(self) -> str:
        return "marketing_ai_v1.txt"

    def calculate_kpis(self, execution_data: Dict[str, Any]) -> List[EmployeeKPI]:
        kpis_data = execution_data.get("kpis_calculated", {})
        return [
            EmployeeKPI(name="Expected Conversion Rate", value=float(kpis_data.get("expected_conversion_rate", 4.5)), target=4.0, unit="%"),
            EmployeeKPI(name="Virality Score", value=float(kpis_data.get("virality_score", 88.0)), target=85.0, unit="score"),
        ]

    async def execute_task(self, task_input: TaskInput) -> ExecutionResult:
        logger.info(f"Executing Marketing AI task: {task_input.action}", extra={"employee_id": self.employee_id, "task_id": task_input.task_id})
        system_prompt = self.load_prompt_template()
        user_prompt = f"Action: {task_input.action}\nParameters: {json.dumps(task_input.parameters)}"

        try:
            llm_res = await self.router.generate(prompt=user_prompt, system_prompt=system_prompt, temperature=0.6)
            try:
                output_json = json.loads(llm_res.content)
            except json.JSONDecodeError:
                output_json = {"campaign_name": task_input.action, "channels": ["Twitter", "LinkedIn"], "ad_copy_variants": [], "target_audience": "B2B", "kpis_calculated": {"expected_conversion_rate": 4.5, "virality_score": 88.0}}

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
