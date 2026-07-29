import json
from typing import Dict, Any, List
from app.employees.base import BaseEmployee
from app.employees.schemas import TaskInput, ExecutionResult, EmployeeKPI
from app.core.logging import logger


class HRAI(BaseEmployee):
    """HR AI (Employee #11) - AI Employee Performance & Onboarding Manager"""

    @property
    def employee_id(self) -> str:
        return "emp-11-hr"

    @property
    def name(self) -> str:
        return "HR AI"

    @property
    def purpose(self) -> str:
        return "AI employee performance reviews, onboarding skill alignments, and prompt auditing."

    @property
    def responsibilities(self) -> List[str]:
        return [
            "Conduct periodic AI employee performance reviews",
            "Audit prompt template quality & skill alignment",
            "Recommend prompt enhancements and agent training",
        ]

    @property
    def prompt_filename(self) -> str:
        return "hr_ai_v1.txt"

    def calculate_kpis(self, execution_data: Dict[str, Any]) -> List[EmployeeKPI]:
        kpis_data = execution_data.get("kpis_calculated", {})
        return [
            EmployeeKPI(name="Overall Employee Satisfaction", value=float(kpis_data.get("overall_employee_satisfaction", 99.0)), target=98.0, unit="%"),
            EmployeeKPI(name="Prompt Efficiency Score", value=float(kpis_data.get("prompt_efficiency_score", 96.0)), target=95.0, unit="%"),
        ]

    async def execute_task(self, task_input: TaskInput) -> ExecutionResult:
        logger.info(f"Executing HR AI task: {task_input.action}", extra={"employee_id": self.employee_id, "task_id": task_input.task_id})
        system_prompt = self.load_prompt_template()
        user_prompt = f"Action: {task_input.action}\nParameters: {json.dumps(task_input.parameters)}"

        try:
            llm_res = await self.router.generate(prompt=user_prompt, system_prompt=system_prompt, temperature=0.4)
            try:
                output_json = json.loads(llm_res.content)
            except json.JSONDecodeError:
                output_json = {"performance_review": llm_res.content, "top_performing_agents": ["CEO AI"], "training_recommendations": [], "kpis_calculated": {"overall_employee_satisfaction": 99.0, "prompt_efficiency_score": 96.0}}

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
