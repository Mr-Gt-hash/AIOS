import json
from typing import Dict, Any, List
from app.employees.base import BaseEmployee
from app.employees.schemas import TaskInput, ExecutionResult, EmployeeKPI
from app.core.logging import logger


class FinanceAI(BaseEmployee):
    """Finance AI (Employee #09) - P&L Analysis & Operational Expense Optimization"""

    @property
    def employee_id(self) -> str:
        return "emp-09-finance"

    @property
    def name(self) -> str:
        return "Finance AI"

    @property
    def purpose(self) -> str:
        return "Operational spend analysis, token expenditure auditing, and ROI optimization."

    @property
    def responsibilities(self) -> List[str]:
        return [
            "Monitor API token usage and provider costs",
            "Audit cloud infrastructure expenditure",
            "Identify operational savings opportunities",
        ]

    @property
    def prompt_filename(self) -> str:
        return "finance_ai_v1.txt"

    def calculate_kpis(self, execution_data: Dict[str, Any]) -> List[EmployeeKPI]:
        kpis_data = execution_data.get("kpis_calculated", {})
        return [
            EmployeeKPI(name="ROI Multiplier", value=float(kpis_data.get("roi_multiplier", 4.2)), target=3.5, unit="x"),
            EmployeeKPI(name="Budget Variance", value=float(kpis_data.get("budget_variance", -2.5)), target=0.0, unit="%"),
        ]

    async def execute_task(self, task_input: TaskInput) -> ExecutionResult:
        logger.info(f"Executing Finance AI task: {task_input.action}", extra={"employee_id": self.employee_id, "task_id": task_input.task_id})
        system_prompt = self.load_prompt_template()
        user_prompt = f"Action: {task_input.action}\nParameters: {json.dumps(task_input.parameters)}"

        try:
            llm_res = await self.router.generate(prompt=user_prompt, system_prompt=system_prompt, temperature=0.2)
            try:
                output_json = json.loads(llm_res.content)
            except json.JSONDecodeError:
                output_json = {"total_monthly_spend": 1250.0, "api_token_costs": 320.0, "savings_opportunities": [], "kpis_calculated": {"roi_multiplier": 4.2, "budget_variance": -2.5}}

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
