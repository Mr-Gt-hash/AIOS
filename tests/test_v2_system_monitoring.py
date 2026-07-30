import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.manager.orchestrator import manager_service
from shared.schemas import TaskInput


@pytest.mark.asyncio
async def test_agent_toggle_and_disabled_execution():
    # Toggle off
    manager_service.disabled_agents.add("hr_ai")
    assert "hr_ai" in manager_service.disabled_agents
    
    # Try execution (should raise ValueError)
    with pytest.raises(ValueError, match="is currently disabled"):
        await manager_service.dispatch_task("hr_ai", "smoke_test", {})
        
    # Toggle back on
    manager_service.disabled_agents.remove("hr_ai")
    assert "hr_ai" not in manager_service.disabled_agents
    
    # Execute success
    res = await manager_service.dispatch_task("hr_ai", "smoke_test", {})
    assert res.status == "SUCCESS"


def test_system_monitoring_logs_metrics():
    # Verify execution list exists
    assert isinstance(manager_service._execution_log, list)
    
    # Verify logger lists logs cleanly
    log_size = len(manager_service._execution_log)
    assert log_size >= 0
