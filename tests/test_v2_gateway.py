import pytest
import sys
import os

# Ensure backend and root are on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.ai_gateway.router import gateway, AIGateway
from shared.schemas import LLMRequest, LLMResponse


@pytest.mark.asyncio
async def test_gateway_chat_and_completion_routing():
    # Instantiate standalone gateway
    gw = AIGateway()
    
    # 1. Chat Completion test (MockProvider)
    req = LLMRequest(
        prompt="Generate content strategy summary",
        system_prompt="You are Marketing AI",
        preferred_provider="mock"
    )
    resp = await gw.route(req)
    assert resp.content is not None
    assert resp.provider == "mock"
    assert resp.model == "mock-v2"
    
    # 2. Standalone Text Completion test
    req_comp = LLMRequest(
        prompt="Synthesize video strategy description",
        preferred_provider="mock"
    )
    resp_comp = await gw.route(req_comp)
    assert resp_comp.content != ""
    assert "Mock" in resp_comp.content
    
    # 3. Model stats and active providers list
    stats = gw.get_usage_stats()
    assert stats["total_requests"] == 2
    assert stats["total_tokens"] > 0
    assert "mock" in stats["by_provider"]
