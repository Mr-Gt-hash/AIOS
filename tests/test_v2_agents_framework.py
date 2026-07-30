import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.base_agent import BaseAgent
from agents.registry import get_roster_registry, get_agent_from_registry


def test_base_agent_lifecycle_and_capabilities():
    # Instantiate Base
    agent = BaseAgent()
    assert agent._initialized is False
    
    # Init
    agent.initialize()
    assert agent._initialized is True
    
    # Register capability
    agent.register_capability(
        action="mock_action",
        description="A mock capability",
        parameters_schema={"param1": {"type": "string"}}
    )
    caps = agent.get_capabilities()
    assert "mock_action" in caps
    assert caps["mock_action"]["description"] == "A mock capability"
    
    # Shutdown
    agent.shutdown()
    assert agent._initialized is False


@pytest.mark.asyncio
async def test_agent_health_check():
    agent = BaseAgent()
    agent.initialize()
    
    health = await agent.check_health()
    assert health["healthy"] is True
    assert health["status"] == "active"
    assert health["employee_id"] == "base"
    
    uninit_agent = BaseAgent()
    health_uninit = await uninit_agent.check_health()
    assert health_uninit["healthy"] is False
    assert health_uninit["status"] == "uninitialized"


def test_registry_resolution():
    registry = get_roster_registry()
    assert len(registry) == 12
    
    # Find Research agent
    research = get_agent_from_registry("research_ai")
    assert research.employee_id == "research_ai"
    assert "cybersecurity_research" in research.get_capabilities()
