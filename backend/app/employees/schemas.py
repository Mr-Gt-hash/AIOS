from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone


class TaskInput(BaseModel):
    task_id: str
    action: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)


class EmployeeKPI(BaseModel):
    name: str
    value: float
    target: float
    unit: str = "%"


class ExecutionResult(BaseModel):
    task_id: str
    employee_id: str
    employee_name: str
    status: str  # "SUCCESS", "FAILED", "PENDING_APPROVAL"
    output_data: Dict[str, Any]
    kpis: List[EmployeeKPI] = Field(default_factory=list)
    tokens_used: int = 0
    executed_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    error_message: Optional[str] = None
