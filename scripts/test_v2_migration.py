"""
AIOS v2.0 Migration Test Suite
Validates the modular architecture: agents/roster.py, services/, shared/
"""
import asyncio
import sys
import os
import json

# Ensure project root is on PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest


# ── Shared Schemas ────────────────────────────────────────────────

def test_task_input_schema():
    from shared.schemas import TaskInput
    task = TaskInput(task_id="t-001", action="test_action", priority="HIGH")
    assert task.task_id == "t-001"
    assert task.action == "test_action"
    assert task.priority == "HIGH"
    assert task.parameters == {}


def test_execution_result_schema():
    from shared.schemas import ExecutionResult
    result = ExecutionResult(
        task_id="t-001", employee_id="ceo_ai", employee_name="CEO AI",
        status="SUCCESS", output_data={"metric": 99.0}
    )
    assert result.status == "SUCCESS"
    assert "metric" in result.output_data


def test_llm_request_schema():
    from shared.schemas import LLMRequest
    req = LLMRequest(prompt="Hello AIOS", temperature=0.5)
    assert req.prompt == "Hello AIOS"
    assert req.temperature == 0.5


def test_employee_kpi_on_target():
    from shared.schemas import EmployeeKPI
    kpi = EmployeeKPI(name="system_health", value=99.5, target=99.0)
    assert kpi.on_target is True
    kpi_miss = EmployeeKPI(name="system_health", value=90.0, target=99.0)
    assert kpi_miss.on_target is False


def test_memory_entry_schema():
    from shared.schemas import MemoryEntry
    mem = MemoryEntry(memory_id="m-001", owner_id="ceo_ai", memory_type="long_term", content="AIOS started")
    assert mem.content == "AIOS started"


def test_approval_request_schema():
    from shared.schemas import ApprovalRequest
    req = ApprovalRequest(
        approval_id="a-001", workflow_name="deploy_prod",
        risk_level="HIGH", description="Deploy to prod", requested_by="ceo_ai"
    )
    assert req.status == "PENDING"


# ── Shared Utils ──────────────────────────────────────────────────

def test_get_logger():
    from shared.utils import get_logger
    logger = get_logger("test")
    assert logger is not None


def test_utc_now_iso():
    from shared.utils import utc_now_iso
    ts = utc_now_iso()
    assert "T" in ts and "Z" in ts or "+" in ts


def test_generate_task_id():
    from shared.utils import generate_task_id
    tid = generate_task_id("agent")
    assert tid.startswith("agent-")


def test_generate_signature():
    from shared.utils import generate_signature, verify_signature
    payload = b"test-payload"
    secret = "super-secret"
    sig = generate_signature(payload, secret)
    assert len(sig) == 64  # SHA256 hex
    assert verify_signature(payload, sig, secret) is True
    assert verify_signature(payload, "wrong-sig", secret) is False


# ── Agents Roster ─────────────────────────────────────────────────

def test_roster_loads_all_agents():
    from agents.roster import get_roster
    roster = get_roster()
    assert len(roster) == 12


def test_roster_has_required_ids():
    from agents.roster import get_roster
    roster = get_roster()
    required = [
        "ceo_ai", "manager_ai", "research_ai", "youtube_ai", "script_ai",
        "thumbnail_ai", "seo_ai", "marketing_ai", "finance_ai",
        "sales_ai", "hr_ai", "customer_support_ai"
    ]
    for eid in required:
        assert eid in roster, f"Missing agent: {eid}"


def test_get_agent_returns_correct_agent():
    from agents.roster import get_agent
    ceo = get_agent("ceo_ai")
    assert ceo.employee_id == "ceo_ai"
    assert ceo.employee_name == "CEO AI"


def test_get_agent_invalid_raises():
    from agents.roster import get_agent
    with pytest.raises(ValueError, match="not in AIOS Roster"):
        get_agent("nonexistent_agent")


def test_list_agents_returns_profiles():
    from agents.roster import list_agents
    profiles = list_agents()
    assert len(profiles) == 12
    for p in profiles:
        assert "employee_id" in p
        assert "employee_name" in p
        assert "department" in p
        assert "kpi_targets" in p


def test_agent_profile_has_personality():
    from agents.roster import get_agent
    research = get_agent("research_ai")
    assert len(research.personality_traits) > 0
    assert research.department == "Intelligence"


# ── AI Gateway ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_gateway_mock_provider_completes():
    from services.ai_gateway.router import AIGateway
    from shared.schemas import LLMRequest
    gw = AIGateway()
    req = LLMRequest(prompt="Summarize AIOS", preferred_provider="mock")
    resp = await gw.route(req)
    assert resp.content is not None
    assert resp.provider == "mock"
    assert resp.tokens_used > 0


@pytest.mark.asyncio
async def test_gateway_ceo_mock_response():
    from services.ai_gateway.router import AIGateway
    from shared.schemas import LLMRequest
    gw = AIGateway()
    req = LLMRequest(
        prompt="CEO AI generate daily briefing",
        system_prompt="You are CEO AI",
        preferred_provider="mock"
    )
    resp = await gw.route(req)
    assert resp.content is not None


@pytest.mark.asyncio
async def test_gateway_usage_tracking():
    from services.ai_gateway.router import AIGateway
    from shared.schemas import LLMRequest
    gw = AIGateway()
    req = LLMRequest(prompt="Test usage", preferred_provider="mock", requester_id="test")
    await gw.route(req)
    stats = gw.get_usage_stats()
    assert stats["total_requests"] >= 1
    assert stats["total_tokens"] > 0
    assert "mock" in stats["by_provider"]


@pytest.mark.asyncio
async def test_gateway_registers_custom_provider():
    from services.ai_gateway.router import AIGateway, MockProvider
    gw = AIGateway()
    gw.register(MockProvider())
    assert "mock" in gw._providers


# ── Manager Service ───────────────────────────────────────────────

def test_manager_sprint_tracker():
    from services.manager.orchestrator import SprintTracker
    st = SprintTracker("Sprint-v2")
    st.add_pending(5)
    st.complete_task(2.5)
    st.complete_task(1.5)
    summary = st.get_summary()
    assert summary["tasks_completed"] == 2
    assert summary["tasks_pending"] == 5
    assert summary["velocity_points"] == 4.0


def test_manager_approval_workflow():
    from services.manager.orchestrator import ApprovalManager
    am = ApprovalManager()
    req = am.submit("deploy_prod", "HIGH", "Deploy to production", "ceo_ai")
    assert req.status == "PENDING"

    approved = am.approve(req.approval_id)
    assert approved.status == "APPROVED"
    assert len(am.list_pending()) == 0


def test_manager_approval_reject():
    from services.manager.orchestrator import ApprovalManager
    am = ApprovalManager()
    req = am.submit("send_email_blast", "MEDIUM", "Send 10k emails", "marketing_ai")
    rejected = am.reject(req.approval_id)
    assert rejected.status == "REJECTED"


def test_manager_delegation_log():
    from services.manager.orchestrator import ManagerService
    from shared.schemas import TaskInput
    ms = ManagerService()
    task = TaskInput(task_id="t-x01", action="research", priority="HIGH")
    dlg = ms.delegate(task, "research_ai")
    assert dlg["delegated_to"] == "research_ai"
    assert dlg["task_id"] == "t-x01"


# ── Full Agent Execution ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_ceo_agent_executes():
    from agents.roster import get_agent
    from services.ai_gateway.router import AIGateway
    from shared.schemas import TaskInput
    gw = AIGateway()
    agent = get_agent("ceo_ai")
    agent.attach_gateway(gw)
    task = TaskInput(task_id="t-ceo-01", action="daily_briefing", context={"source": "test"})
    result = await agent.execute(task)
    assert result.status == "SUCCESS"
    assert result.employee_id == "ceo_ai"


@pytest.mark.asyncio
async def test_finance_agent_executes():
    from agents.roster import get_agent
    from services.ai_gateway.router import AIGateway
    from shared.schemas import TaskInput
    gw = AIGateway()
    agent = get_agent("finance_ai")
    agent.attach_gateway(gw)
    task = TaskInput(task_id="t-fin-01", action="budget_review", context={"quarter": "Q3"})
    result = await agent.execute(task)
    assert result.status == "SUCCESS"
    assert result.employee_id == "finance_ai"


@pytest.mark.asyncio
async def test_all_agents_execute():
    """Smoke test: verify every agent can execute a task without exceptions."""
    from agents.roster import get_roster
    from services.ai_gateway.router import AIGateway
    from shared.schemas import TaskInput
    gw = AIGateway()
    roster = get_roster()
    errors = []
    for eid, agent in roster.items():
        agent.attach_gateway(gw)
        task = TaskInput(task_id=f"smoke-{eid}", action="smoke_test", context={"source": "test_suite"})
        try:
            result = await agent.execute(task)
            assert result.status == "SUCCESS", f"{eid} returned {result.status}"
        except Exception as e:
            errors.append(f"{eid}: {e}")
    assert not errors, f"Agent execution failures: {errors}"


if __name__ == "__main__":
    print("🚀 AIOS v2.0 Test Suite")
    print("Running: pytest scripts/test_v2_migration.py -v")
    import subprocess
    result = subprocess.run(
        [sys.executable, "-m", "pytest", __file__, "-v", "--tb=short"],
        cwd=os.path.dirname(os.path.dirname(__file__))
    )
    sys.exit(result.returncode)
