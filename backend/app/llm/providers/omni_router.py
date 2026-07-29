import httpx
from typing import Optional, Any, Dict
from app.llm.base import BaseLLMProvider, LLMResponse
from app.core.config import settings
from app.core.logging import logger


class OmniRouterProvider(BaseLLMProvider):
    """Primary LLM Router provider using OmniRouter interface."""

    def __init__(self, api_url: Optional[str] = None, api_key: Optional[str] = None):
        self.api_url = api_url or settings.OMNIROUTER_API_URL
        self.api_key = api_key or settings.OMNIROUTER_API_KEY

    @property
    def provider_name(self) -> str:
        return "omni_router"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs: Any,
    ) -> LLMResponse:
        target_model = model or "omni-smart-v1"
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
            **kwargs,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.api_url}/chat/completions",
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
            logger.error(f"OmniRouter generation error: {str(e)}")
            raise RuntimeError(f"OmniRouter execution failed: {str(e)}")
