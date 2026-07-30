"""
AIOS AI Gateway Service (v2.0)
Dedicated service for LLM provider routing, retry management,
token usage tracking, and pluggable provider registration.
"""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import httpx

from shared.schemas import LLMRequest, LLMResponse
from shared.utils import get_logger
from shared.cache import performance_cache

logger = get_logger("aios.ai-gateway")


# ── Provider Base ────────────────────────────────────────────────

class BaseProvider:
    """Abstract interface for every LLM provider plugged into AI Gateway."""

    @property
    def name(self) -> str:
        raise NotImplementedError

    async def complete(self, request: LLMRequest) -> LLMResponse:
        raise NotImplementedError


# ── OmniRouter Provider ───────────────────────────────────────────

class OmniRouterProvider(BaseProvider):
    def __init__(self, api_url: str = "", api_key: str = ""):
        self.api_url = api_url or "https://api.omnirouter.ai/v1"
        self.api_key = api_key

    @property
    def name(self) -> str:
        return "omni_router"

    async def complete(self, request: LLMRequest) -> LLMResponse:
        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})

        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": request.model or "omni-smart-v1",
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(f"{self.api_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return LLMResponse(
                content=data["choices"][0]["message"]["content"],
                model=request.model or "omni-smart-v1",
                provider=self.name,
                tokens_used=data.get("usage", {}).get("total_tokens", 0),
                raw_response=data,
            )


# ── Mock Provider (dev / test) ────────────────────────────────────

class MockProvider(BaseProvider):
    @property
    def name(self) -> str:
        return "mock"

    async def complete(self, request: LLMRequest) -> LLMResponse:
        import json
        if "CEO AI" in (request.system_prompt or "") or "CEO" in request.prompt:
            content = json.dumps({
                "executive_summary": "AIOS v2.0 Gateway: Operations nominal. All 12 agents active.",
                "key_decisions": ["Scaled AI Gateway concurrency for YouTube and Marketing AI"],
                "delegated_tasks": [
                    {"to": "Manager AI", "task": "Audit v2.0 sprint velocity"}
                ],
                "risk_assessment": {"risk_level": "LOW", "mitigation_plan": "Continue monitoring."},
                "kpis_calculated": {"system_health": 99.9, "task_completion_rate": 96.0, "active_ai_employees": 12}
            })
        else:
            content = f"[AIOS v2.0 Mock] Processed: {request.prompt[:60]}..."
        return LLMResponse(content=content, model="mock-v2", provider=self.name, tokens_used=120)


# ── AI Gateway Router ─────────────────────────────────────────────

class AIGateway:
    """
    Central AI Gateway managing:
    - Provider registration (pluggable)
    - Priority-based fallback routing
    - Per-request token usage tracking
    - Retry with exponential backoff
    """

    def __init__(self):
        self._providers: Dict[str, BaseProvider] = {}
        self._usage_log: List[Dict[str, Any]] = []
        self._primary: str = "mock"

        # Register built-in providers
        self.register(MockProvider())
        self.register(OmniRouterProvider())

    def register(self, provider: BaseProvider) -> None:
        self._providers[provider.name] = provider
        logger.info(f"AI Gateway: registered provider '{provider.name}'")

    def set_primary(self, name: str) -> None:
        if name not in self._providers:
            raise ValueError(f"Provider '{name}' not registered in AI Gateway.")
        self._primary = name

    async def route(
        self,
        request: LLMRequest,
        max_retries: int = 3,
    ) -> LLMResponse:
        """Route request through primary provider, fallback on failure, check cache first."""
        # Calculate cache key
        prompt_hash = hash(request.prompt)
        sys_hash = hash(request.system_prompt or "")
        cache_key = f"llm:{prompt_hash}:{sys_hash}:{request.model or 'default'}:{request.temperature}"
        
        # Check cache
        cached_resp = performance_cache.get(cache_key)
        if cached_resp is not None:
            logger.info(f"AI Gateway: CACHE HIT for prompt hash {prompt_hash}")
            return cached_resp

        preferred = request.preferred_provider or self._primary
        fallback_chain = [preferred] + [p for p in ["omni_router", "mock"] if p != preferred]

        last_error: Optional[Exception] = None
        for provider_name in fallback_chain:
            provider = self._providers.get(provider_name)
            if not provider:
                continue

            for attempt in range(1, max_retries + 1):
                try:
                    t0 = time.monotonic()
                    response = await provider.complete(request)
                    latency_ms = round((time.monotonic() - t0) * 1000, 2)
                    response.latency_ms = latency_ms

                    # Track usage
                    self._usage_log.append({
                        "provider": provider_name,
                        "tokens": response.tokens_used,
                        "latency_ms": latency_ms,
                        "requester": request.requester_id,
                    })
                    logger.info(
                        f"AI Gateway: routed via '{provider_name}' | "
                        f"tokens={response.tokens_used} | latency={latency_ms}ms"
                    )
                    # Cache response
                    performance_cache.set(cache_key, response, ttl_seconds=300)
                    return response
                except Exception as e:
                    backoff = 2 ** (attempt - 1)
                    logger.warning(
                        f"AI Gateway: '{provider_name}' attempt {attempt} failed ({e}). "
                        f"Retrying in {backoff}s..."
                    )
                    import asyncio
                    await asyncio.sleep(backoff)
                    last_error = e

        raise RuntimeError(f"AI Gateway: all providers exhausted. Last error: {last_error}")

    def get_usage_stats(self) -> Dict[str, Any]:
        """Return aggregated token usage statistics."""
        if not self._usage_log:
            return {"total_requests": 0, "total_tokens": 0, "by_provider": {}}

        by_provider: Dict[str, int] = {}
        total_tokens = 0
        for entry in self._usage_log:
            p = entry["provider"]
            t = entry.get("tokens", 0)
            by_provider[p] = by_provider.get(p, 0) + t
            total_tokens += t

        return {
            "total_requests": len(self._usage_log),
            "total_tokens": total_tokens,
            "by_provider": by_provider,
            "log": self._usage_log[-10:],
        }


# Singleton gateway instance
gateway = AIGateway()
