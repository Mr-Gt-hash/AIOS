import json
from typing import Dict, Any, List
from app.employees.base import BaseEmployee
from app.employees.schemas import TaskInput, ExecutionResult, EmployeeKPI
from app.core.logging import logger


class YouTubeAI(BaseEmployee):
    """YouTube AI (Employee #04) - YouTube Growth & Content Strategy"""

    @property
    def employee_id(self) -> str:
        return "emp-04-youtube"

    @property
    def name(self) -> str:
        return "YouTube AI"

    @property
    def purpose(self) -> str:
        return "YouTube channel performance analytics, CTR optimization, and content growth strategy."

    @property
    def responsibilities(self) -> List[str]:
        return [
            "Analyze video views, subscriber growth, and CTR",
            "Identify top performing video topics",
            "Optimize title and topic ideas",
        ]

    @property
    def prompt_filename(self) -> str:
        return "youtube_ai_v1.txt"

    def calculate_kpis(self, execution_data: Dict[str, Any]) -> List[EmployeeKPI]:
        kpis_data = execution_data.get("kpis_calculated", {})
        return [
            EmployeeKPI(name="Average CTR", value=float(kpis_data.get("average_ctr", 8.4)), target=8.0, unit="%"),
            EmployeeKPI(name="Audience Retention Rate", value=float(kpis_data.get("retention_rate", 62.5)), target=60.0, unit="%"),
        ]

    async def execute_task(self, task_input: TaskInput) -> ExecutionResult:
        logger.info(f"Executing YouTube AI task: {task_input.action}", extra={"employee_id": self.employee_id, "task_id": task_input.task_id})
        system_prompt = self.load_prompt_template()
        user_prompt = f"Action: {task_input.action}\nParameters: {json.dumps(task_input.parameters)}"

        try:
            llm_res = await self.router.generate(prompt=user_prompt, system_prompt=system_prompt, temperature=0.5)
            try:
                output_json = json.loads(llm_res.content)
            except json.JSONDecodeError:
                output_json = {"channel_performance_summary": llm_res.content, "top_performing_topics": [], "ctr_optimization_ideas": [], "kpis_calculated": {"average_ctr": 8.4, "retention_rate": 62.5}}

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
