from typing import Dict, List, Optional, Any
from app.employees.base import BaseEmployee
from app.employees.ceo_ai import CEOAI
from app.employees.manager_ai import ManagerAI
from app.employees.research_ai import ResearchAI
from app.employees.youtube_ai import YouTubeAI
from app.employees.script_ai import ScriptAI
from app.employees.thumbnail_ai import ThumbnailAI
from app.employees.seo_ai import SEOAI
from app.employees.marketing_ai import MarketingAI
from app.employees.finance_ai import FinanceAI
from app.employees.sales_ai import SalesAI
from app.employees.hr_ai import HRAI
from app.employees.customer_support_ai import CustomerSupportAI
from app.employees.developer_ai import DeveloperAI
from app.employees.browser_ai import BrowserAI
from app.employees.schemas import TaskInput, ExecutionResult
from app.core.logging import logger


class EmployeeFactory:
    """Registry & Factory for all AIOS AI Employees."""

    def __init__(self):
        self._roster: Dict[str, BaseEmployee] = {}
        self._register_all_employees()

    def _register_all_employees(self) -> None:
        employees: List[BaseEmployee] = [
            CEOAI(),
            ManagerAI(),
            ResearchAI(),
            YouTubeAI(),
            ScriptAI(),
            ThumbnailAI(),
            SEOAI(),
            MarketingAI(),
            FinanceAI(),
            SalesAI(),
            HRAI(),
            CustomerSupportAI(),
            DeveloperAI(),
            BrowserAI(),
        ]
        for emp in employees:
            self._roster[emp.employee_id] = emp
            # Also register key aliases (e.g., 'ceo', 'manager')
            short_alias = emp.employee_id.split("-")[-1]
            self._roster[short_alias] = emp

        logger.info(f"Successfully registered full roster of 12 AI Employees in AIOS Factory.")

    def get_employee(self, employee_id: str) -> Optional[BaseEmployee]:
        """Look up employee by ID (e.g. 'emp-01-ceo') or short alias (e.g. 'ceo')."""
        return self._roster.get(employee_id.lower())

    def list_employees(self) -> List[Dict[str, Any]]:
        """Return full AI employee roster metadata."""
        seen = set()
        roster_info = []
        for emp in self._roster.values():
            if emp.employee_id in seen:
                continue
            seen.add(emp.employee_id)
            roster_info.append({
                "employee_id": emp.employee_id,
                "name": emp.name,
                "purpose": emp.purpose,
                "responsibilities": emp.responsibilities,
            })
        return roster_info

    async def execute_task(self, employee_id: str, task_input: TaskInput) -> ExecutionResult:
        """Route task execution dynamically to the specified AI employee."""
        emp = self.get_employee(employee_id)
        if not emp:
            raise KeyError(f"AI Employee '{employee_id}' not found in registry roster.")
        return await emp.execute_task(task_input)


employee_factory = EmployeeFactory()
