import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
import pytest
from app.employees.ceo_ai import CEOAI
from app.employees.schemas import TaskInput
from app.llm.router import LLMRouter
from app.llm.providers.openai_provider import MockLLMProvider


@pytest.mark.asyncio
async def test_ceo_ai_execution():
    # Setup router with mock provider
    router = LLMRouter()
    router.primary_provider = "mock"
    
    ceo = CEOAI(router=router)
    assert ceo.employee_id == "emp-01-ceo"
    assert ceo.name == "CEO AI"
    
    task_input = TaskInput(
        task_id="task-001",
        action="Daily Briefing Synthesis",
        parameters={"date": "2026-07-29"},
        context={"workflows_executed": 5},
    )

    result = await ceo.execute_task(task_input)
    assert result.status in ["SUCCESS", "PENDING_APPROVAL"]
    assert result.employee_id == "emp-01-ceo"
    assert "executive_summary" in result.output_data
    assert len(result.kpis) > 0
    assert result.kpis[0].name == "System Health Score"
