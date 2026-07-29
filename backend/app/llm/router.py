from typing import Dict, Optional, Any
from app.llm.base import BaseLLMProvider, LLMResponse
from app.llm.providers.omni_router import OmniRouterProvider
from app.llm.providers.openai_provider import OpenAIProvider, MockLLMProvider
from app.core.config import settings
from app.core.logging import logger


class LLMRouter:
    """OmniRouter Primary Router with automatic provider fallbacks."""

    def __init__(self):
        self.providers: Dict[str, BaseLLMProvider] = {
            "omni_router": OmniRouterProvider(),
            "openai": OpenAIProvider(),
            "mock": MockLLMProvider(),
        }
        self.primary_provider = settings.PRIMARY_LLM_PROVIDER

    def register_provider(self, provider: BaseLLMProvider) -> None:
        self.providers[provider.provider_name] = provider
        logger.info(f"Registered LLM Provider: {provider.provider_name}")

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        preferred_provider: Optional[str] = None,
        **kwargs: Any,
    ) -> LLMResponse:
        provider_name = preferred_provider or self.primary_provider
        
        # Priority fallback chain
        fallback_chain = [provider_name]
        for p in ["omni_router", "openai", "mock"]:
            if p not in fallback_chain:
                fallback_chain.append(p)

        last_error = None
        for p_name in fallback_chain:
            provider = self.providers.get(p_name)
            if not provider:
                continue

            try:
                logger.info(f"Routing LLM request via provider: {p_name}")
                return await provider.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs,
                )
            except Exception as e:
                logger.warning(f"Provider '{p_name}' failed: {str(e)}. Attempting fallback...")
                last_error = e

        raise RuntimeError(f"All LLM providers in fallback chain failed. Last error: {str(last_error)}")


llm_router = LLMRouter()
