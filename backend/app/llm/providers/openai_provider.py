import json
import httpx
from typing import Optional, Any
from app.llm.base import BaseLLMProvider, LLMResponse
from app.core.config import settings
from app.core.logging import logger


class OpenAIProvider(BaseLLMProvider):
    """Fallback LLM provider for OpenAI."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY

    @property
    def provider_name(self) -> str:
        return "openai"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs: Any,
    ) -> LLMResponse:
        target_model = model or "gpt-4o"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    json=payload,
                    headers=headers,
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                tokens_used = data.get("usage", {}).get("total_tokens", 0)

                return LLMResponse(
                    content=content,
                    model=target_model,
                    provider=self.provider_name,
                    tokens_used=tokens_used,
                    raw_response=data,
                )
        except Exception as e:
            logger.error(f"OpenAI generation error: {str(e)}")
            raise RuntimeError(f"OpenAI execution failed: {str(e)}")


class MockLLMProvider(BaseLLMProvider):
    """Mock LLM Provider for local development, offline mode, and unit tests."""

    @property
    def provider_name(self) -> str:
        return "mock"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs: Any,
    ) -> LLMResponse:
        # Generate structured JSON mock response if CEO AI prompt detected
        if "CEO AI" in (system_prompt or "") or "CEO" in prompt:
            mock_content = json.dumps({
                "executive_summary": "AIOS Operational Briefing: Operations nominal. 3 workflows executed successfully across YouTube and GitHub.",
                "key_decisions": [
                    "Approved scaling n8n workflow concurrency for SEO and Marketing AI",
                    "Delegated YouTube Script synthesis to Script AI for Q3 video roadmap"
                ],
                "delegated_tasks": [
                    {"to": "Manager AI", "task": "Coordinate sprint velocity for backend API rollout"},
                    {"to": "YouTube AI", "task": "Analyze top 5 performing competitor thumbnail CTRs"}
                ],
                "risk_assessment": {
                    "risk_level": "LOW",
                    "mitigation_plan": "Maintain strict rate-limiting on third-party integration webhooks."
                },
                "kpis_calculated": {
                    "system_health": 99.8,
                    "task_completion_rate": 95.0,
                    "active_ai_employees": 12
                }
            })
        else:
            mock_content = f"Mock response generated for prompt: {prompt[:50]}..."

        return LLMResponse(
            content=mock_content,
            model=model or "mock-model-v1",
            provider=self.provider_name,
            tokens_used=150,
            raw_response={"status": "mock_success"},
        )
