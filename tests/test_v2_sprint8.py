import pytest
import os
import sys
import sqlite3
import json

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.manager.employee_service import EmployeeService, CustomEmployeeProfile
from agents.registry import get_roster_registry, get_agent_from_registry
from agents.tools import execute_tool
from shared.schemas import TaskInput


def test_employee_database_initialization():
    test_db = "auth_employee_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = EmployeeService(db_path=test_db)

    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    
    assert "custom_employees" in tables
    assert "employee_memory" in tables
    assert "employee_conversation_history" in tables

    conn.close()
    if os.path.exists(test_db):
        os.remove(test_db)


def test_custom_employee_crud():
    test_db = "auth_employee_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = EmployeeService(db_path=test_db)

    # 1. Create employee
    emp = service.create_employee(
        name="Outbound Lead Gen",
        department="Marketing",
        specialization="Lead list building, campaigns copy drafting",
        system_prompt="You are Lead Gen AI.",
        workspace_id="wsp-mock-123",
        tools=["search", "email"]
    )
    assert emp.name == "Outbound Lead Gen"
    assert emp.department == "Marketing"
    assert "search" in emp.tools

    # 2. List employees
    emps = service.list_employees("wsp-mock-123")
    assert len(emps) == 1
    assert emps[0].employee_id == emp.employee_id

    # 3. Update employee
    updated = service.update_employee(
        employee_id=emp.employee_id,
        name="Outbound Lead Gen V2",
        tools=["search", "email", "notion"]
    )
    assert updated is not None
    assert updated.name == "Outbound Lead Gen V2"
    assert "notion" in updated.tools

    # 4. Get employee
    fetched = service.get_employee(emp.employee_id)
    assert fetched.name == "Outbound Lead Gen V2"

    # 5. Delete employee
    success = service.delete_employee(emp.employee_id)
    assert success is True
    assert service.get_employee(emp.employee_id) is None

    if os.path.exists(test_db):
        os.remove(test_db)


def test_employee_memory_and_conversation_history():
    test_db = "auth_employee_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    service = EmployeeService(db_path=test_db)
    emp_id = "emp-test-999"

    # Memory check
    m1 = service.add_memory(emp_id, "Always write response drafts in JSON.")
    m2 = service.add_memory(emp_id, "Client preferred language is Spanish.")
    
    mems = service.list_memory(emp_id)
    assert len(mems) == 2
    assert mems[0].content == "Client preferred language is Spanish." # Descending order check

    # History log check
    service.log_conversation(
        employee_id=emp_id,
        task_id="task-mock-abc",
        action="draft_reply",
        parameters={"email": "client@test.com"},
        response={"summary": "Email drafted in Spanish."}
    )
    
    hist = service.get_conversation_history(emp_id)
    assert len(hist) == 1
    assert hist[0].action == "draft_reply"
    assert hist[0].parameters["email"] == "client@test.com"

    if os.path.exists(test_db):
        os.remove(test_db)


def test_programmatic_tools_dispatcher():
    # 1. Search
    res_search = execute_tool("search", {"query": "marketing metrics"})
    assert res_search["status"] == "success"
    assert len(res_search["results"]) > 0

    # 2. Email
    res_email = execute_tool("email", {"to": "ceo@domain.com", "subject": "Quarterly Reports", "body": "Attached PDF"})
    assert res_email["status"] == "success"
    assert "message_id" in res_email

    # 3. Notion
    res_notion = execute_tool("notion", {"title": "Team Goals", "content": "Complete Sprint 8"})
    assert res_notion["status"] == "success"
    assert "page_id" in res_notion

    # 4. GitHub
    res_github = execute_tool("github", {"repo": "google/aios", "title": "Critical Bug", "body": "NameError fixed"})
    assert res_github["status"] == "success"
    assert res_github["issue_number"] == 42

    # 5. S3
    res_s3 = execute_tool("s3", {"filename": "backup.sql", "content": "sql dump content"})
    assert res_s3["status"] == "success"
    assert res_s3["bucket"] == "aios-user-backups"


@pytest.mark.asyncio
async def test_active_tool_calling_injection_flow(monkeypatch):
    """Verifies BaseAgent handles tool call response loops correctly."""
    # Create simple mock agent
    from agents.base_agent import BaseAgent
    
    class MockToolCallingAgent(BaseAgent):
        employee_id = "mock_tool_calling_ai"
        employee_name = "Mock Tool Calling Agent"
        
        def __init__(self):
            super().__init__()
            self.register_capability("test_tool", "test", {})
        
        async def handle_test_tool(self, params, context):
            # First return requests a search tool call
            return {
                "tool_calls": [
                    {
                        "name": "search",
                        "parameters": {"query": "Sprint 8 details"}
                    }
                ]
            }

    agent = MockToolCallingAgent()
    agent.initialize()
    
    # Mock LLM calls to return final synthesized answer when tool output is fed back
    llm_calls = []
    async def mock_llm_call(prompt, system_prompt=None):
        llm_calls.append((prompt, system_prompt))
        if "Tool 'search' returned" in prompt:
            return '{"status": "success", "summary": "Search confirmed Sprint 8 AI Employees are live."}'
        return ""
        
    monkeypatch.setattr(agent, "_llm", mock_llm_call)
    
    task = TaskInput(
        task_id="task-tool-call-1",
        action="test_tool",
        parameters={},
        priority="NORMAL"
    )
    
    # Execute task
    res = await agent.execute(task)
    
    assert res.status == "SUCCESS"
    assert res.output_data["summary"] == "Search confirmed Sprint 8 AI Employees are live."
    assert "tool_execution_log" in res.output_data
    assert res.output_data["tool_execution_log"]["tool"] == "search"
