import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.employees.factory import employee_factory
from app.employees.schemas import TaskInput


def test_factory_roster_contains_all_12_employees():
    roster = employee_factory.list_employees()
    assert len(roster) >= 12
    ids = [emp["employee_id"] for emp in roster]
    assert "emp-01-ceo" in ids
    assert "emp-02-manager" in ids
    assert "emp-03-research" in ids
    assert "emp-04-youtube" in ids
    assert "emp-05-script" in ids
    assert "emp-06-thumbnail" in ids
    assert "emp-07-seo" in ids
    assert "emp-08-marketing" in ids
    assert "emp-09-finance" in ids
    assert "emp-10-sales" in ids
    assert "emp-11-hr" in ids
    assert "emp-12-support" in ids


@pytest.mark.asyncio
@pytest.mark.parametrize("emp_alias", [
    "ceo", "manager", "research", "youtube", "script",
    "thumbnail", "seo", "marketing", "finance", "sales", "hr", "support"
])
async def test_employee_execution_lifecycle(emp_alias: str):
    emp = employee_factory.get_employee(emp_alias)
    assert emp is not None

    task_input = TaskInput(
        task_id=f"test-task-{emp_alias}",
        action=f"Execute operational task for {emp.name}",
        parameters={"sample_param": "value"},
    )
    result = await emp.execute_task(task_input)
    assert result.status in ["SUCCESS", "PENDING_APPROVAL"]
    assert result.employee_id == emp.employee_id
    assert len(result.kpis) > 0


@pytest.mark.asyncio
async def test_dynamic_api_employee_execution():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/employees/sales/execute",
            json={
                "task_id": "api-sales-01",
                "action": "Score Inbound Leads",
                "parameters": {"leads_count": 5}
            }
        )
    assert response.status_code == 200
    data = response.json()
    assert data["employee_id"] == "emp-10-sales"
    assert data["status"] == "SUCCESS"
