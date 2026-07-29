from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pathlib import Path
from app.employees.schemas import TaskInput, ExecutionResult, EmployeeKPI
from app.llm.router import llm_router, LLMRouter
from app.core.config import settings
from app.core.logging import logger


class BaseEmployee(ABC):
    """
    Abstract base class for all AI Employees in AIOS.
    Enforces unified architectural contract: Purpose, Responsibilities, Inputs, Outputs,
    Prompt Templating, Memory integration, Logging, Error handling, and KPI tracking.
    """

    def __init__(self, router: Optional[LLMRouter] = None):
        self.router = router or llm_router

    @property
    @abstractmethod
    def employee_id(self) -> str:
        """Unique identifier (e.g. 'emp-01-ceo')"""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable employee name (e.g. 'CEO AI')"""
        pass

    @property
    @abstractmethod
    def purpose(self) -> str:
        """Core purpose of the AI Employee"""
        pass

    @property
    @abstractmethod
    def responsibilities(self) -> List[str]:
        """List of key operational responsibilities"""
        pass

    @property
    @abstractmethod
    def prompt_filename(self) -> str:
        """Prompt file name located in prompts/ directory"""
        pass

    def load_prompt_template(self) -> str:
        """Loads prompt template from the configured prompts directory."""
        prompt_path = settings.PROMPT_TEMPLATES_DIR / self.prompt_filename
        if not prompt_path.exists():
            # Fallback if prompts dir path not found directly
            prompt_path = Path(__file__).resolve().parent.parent.parent.parent / "prompts" / self.prompt_filename

        if prompt_path.exists():
            return prompt_path.read_text(encoding="utf-8")
        else:
            logger.warning(f"Prompt template file {self.prompt_filename} not found. Using default internal system prompt.")
            return f"You are {self.name}, responsible for: {', '.join(self.responsibilities)}."

    @abstractmethod
    async def execute_task(self, task_input: TaskInput) -> ExecutionResult:
        """Execute delegated operational task."""
        pass

    @abstractmethod
    def calculate_kpis(self, execution_data: Dict[str, Any]) -> List[EmployeeKPI]:
        """Calculate employee KPIs based on execution data."""
        pass
