import pytest
import os
import sys
import sqlite3
import json

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.manager.workflow_engine import WorkflowEngine, encrypt_key, decrypt_key
from shared.schemas import TaskInput


def test_workflow_database_initialization():
    test_db = "auth_workflow_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    engine = WorkflowEngine(db_path=test_db)

    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in cursor.fetchall()]
    
    assert "workflows" in tables
    assert "workflow_runs" in tables
    assert "encrypted_api_keys" in tables

    conn.close()
    if os.path.exists(test_db):
        os.remove(test_db)


def test_encryption_decryption_wrappers():
    raw = "sk-proj-openai-key-secret-12345"
    enc = encrypt_key(raw)
    assert enc != raw
    
    dec = decrypt_key(enc)
    assert dec == raw


def test_workflow_crud():
    test_db = "auth_workflow_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    engine = WorkflowEngine(db_path=test_db)
    workspace_id = "wsp-mock-456"

    # 1. Create Workflow blueprint
    wf = engine.create_workflow(
        name="Auto Campaigns Outbox",
        workspace_id=workspace_id,
        nodes=[
            {"id": "n1", "type": "trigger", "name": "Trigger Node", "parameters": {}},
            {"id": "n2", "type": "ai_employee", "name": "Writer", "parameters": {"employee_id": "content_writer_ai"}},
            {"id": "n3", "type": "api_integration", "name": "Slack Notify", "parameters": {"provider": "slack"}}
        ],
        edges=[
            {"source": "n1", "target": "n2"},
            {"source": "n2", "target": "n3"}
        ]
    )
    assert wf.name == "Auto Campaigns Outbox"
    assert len(wf.nodes) == 3
    assert len(wf.edges) == 2

    # 2. List workflows
    wfs = engine.list_workflows(workspace_id)
    assert len(wfs) == 1
    assert wfs[0].workflow_id == wf.workflow_id

    # 3. Update workflow name
    updated = engine.update_workflow(wf.workflow_id, name="Auto Campaigns Outbox V2")
    assert updated is not None
    assert updated.name == "Auto Campaigns Outbox V2"

    # 4. Delete workflow
    deleted = engine.delete_workflow(wf.workflow_id)
    assert deleted is True

    if os.path.exists(test_db):
        os.remove(test_db)


@pytest.mark.asyncio
async def test_sequential_workflow_execution_success(monkeypatch):
    test_db = "auth_workflow_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)

    engine = WorkflowEngine(db_path=test_db)
    
    # Register a mock workflow blueprint
    wf = engine.create_workflow(
        name="Mock Pipeline",
        workspace_id="wsp-999",
        nodes=[
            {"id": "n1", "type": "trigger", "name": "Start", "parameters": {"default_payload": {"status": "start"}}},
            {"id": "n2", "type": "ai_employee", "name": "Agent Node", "parameters": {"employee_id": "seo_ai", "action": "optimize"}},
            {"id": "n3", "type": "api_integration", "name": "Slack Notify", "parameters": {"provider": "slack", "action": "post_message"}},
            {"id": "n4", "type": "conditional", "name": "Check Success", "parameters": {"expression": "status == 'success'"}}
        ],
        edges=[
            {"source": "n1", "target": "n2"},
            {"source": "n2", "target": "n3"},
            {"source": "n3", "target": "n4"}
        ]
    )

    # Mock dispatch_task of manager_service
    class MockResult:
        status = "SUCCESS"
        output_data = {"status": "success", "summary": "SEO Optimized meta description."}
    
    async def mock_dispatch(*args, **kwargs):
        return MockResult()

    from services.manager.orchestrator import manager_service
    monkeypatch.setattr(manager_service, "dispatch_task", mock_dispatch)

    # Run execution
    run = await engine.execute_workflow(wf.workflow_id, {"init_var": 123})
    
    assert run.status == "SUCCESS"
    assert len(run.logs) > 3
    # First step after init is trigger
    assert any("Trigger payload parsed" in log["message"] for log in run.logs)
    assert any("Executing API Integration 'slack'" in log["message"] for log in run.logs)

    if os.path.exists(test_db):
        os.remove(test_db)
