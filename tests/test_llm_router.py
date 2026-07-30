import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
import pytest
from app.llm.router import LLMRouter
from app.llm.providers.openai_provider import MockLLMProvider


@pytest.mark.asyncio
async def test_llm_router_mock_fallback():
    router = LLMRouter()
    # Force use of mock provider for unit testing
    response = await router.generate(
        prompt="Test prompt for AIOS router",
        preferred_provider="mock",
    )
    assert response is not None
    assert response.provider == "mock"
    assert "mock" in response.model
    assert response.content != ""


@pytest.mark.asyncio
async def test_omni_router_registration():
    router = LLMRouter()
    mock_prov = MockLLMProvider()
    router.register_provider(mock_prov)
    assert "mock" in router.providers
