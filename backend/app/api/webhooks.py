from fastapi import APIRouter, Depends, HTTPException, status, Header
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
import json

from app.core.logging import logger
from app.core.security import get_current_user, UserTokenData
from app.employees.ceo_ai import CEOAI
from app.employees.schemas import TaskInput, ExecutionResult

router = APIRouter(prefix="/workflows", tags=["n8n Workflows"])
ceo_ai = CEOAI()


class WorkflowPayload(BaseModel):
    workflow_name: str
    trigger_type: str  # "cron", "webhook", "event"
    payload: Dict[str, Any] = Field(default_factory=dict)
    context: Dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@router.post("/dispatch", response_model=ExecutionResult)
async def generic_workflow_dispatch(
    data: WorkflowPayload,
    user: UserTokenData = Depends(get_current_user),
):
    """
    Generic webhook endpoint for n8n workflow execution.
    Routes execution to appropriate AI employee based on workflow domain.
    """
    logger.info(
        f"Inbound n8n workflow dispatch: {data.workflow_name} (Trigger: {data.trigger_type})",
        extra={"task_id": f"wf-{data.workflow_name}"},
    )

    task_input = TaskInput(
        task_id=f"wf-{data.workflow_name}-{int(datetime.now(timezone.utc).timestamp())}",
        action=f"Process Workflow: {data.workflow_name}",
        parameters=data.payload,
        context={**data.context, "trigger_type": data.trigger_type},
    )

    # Route to CEO AI for executive level workflows
    if "briefing" in data.workflow_name.lower() or "report" in data.workflow_name.lower() or "ceo" in data.workflow_name.lower():
        result = await ceo_ai.execute_task(task_input)
    else:
        # Default execution fallback for operational workflows
        result = await ceo_ai.execute_task(task_input)

    return result


@router.post("/daily-briefing", response_model=ExecutionResult)
async def trigger_daily_briefing(data: WorkflowPayload):
    """Specific endpoint for n8n Daily Briefing Cron Workflow."""
    task_input = TaskInput(
        task_id=f"wf-daily-briefing-{int(datetime.now(timezone.utc).timestamp())}",
        action="Synthesize Executive Daily Briefing",
        parameters=data.payload,
        context=data.context,
    )
    return await ceo_ai.execute_task(task_input)


@router.post("/weekly-ceo-report", response_model=ExecutionResult)
async def trigger_weekly_ceo_report(data: WorkflowPayload):
    """Specific endpoint for n8n Weekly CEO Report Workflow."""
    task_input = TaskInput(
        task_id=f"wf-weekly-report-{int(datetime.now(timezone.utc).timestamp())}",
        action="Synthesize Weekly CEO Report & Cross-Department KPIs",
        parameters=data.payload,
        context=data.context,
    )
    return await ceo_ai.execute_task(task_input)
