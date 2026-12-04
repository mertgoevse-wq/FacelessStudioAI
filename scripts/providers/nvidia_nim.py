#!/usr/bin/env python3
"""
NVIDIA NIM Provider Gateway for Faceless Studio AI
Unified API Gateway with Rate Limiting, Retry Logic, Cost Tracking, Circuit Breaker
Supports: Text Generation (Llama 3.1), TTS (Riva/Parakeet), Video Gen (Omni), Embeddings (NV-Embed-QA)
"""

import asyncio
import json
import logging
import os
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, ClassVar

import httpx
from dotenv import load_dotenv
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

# Load environment variables
load_dotenv()
load_dotenv()

logger = logging.getLogger(__name__)


class ProviderType(str, Enum):
    NVIDIA_NIM = "nvidia_nim"
    OLLAMA = "ollama"
    LM_STUDIO = "lm_studio"
    GROQ = "groq"
    GEMINI = "gemini"
    OPENROUTER = "openrouter"


class ModelCapability(str, Enum):
    TEXT_GENERATION = "text_generation"
    TTS = "tts"
    VIDEO_GENERATION = "video_generation"
    EMBEDDINGS = "embeddings"
    IMAGE_GENERATION = "image_generation"


@dataclass
class ModelInfo:
    id: str
    name: str
    capabilities: list[ModelCapability]
    max_tokens: int = 4096
    cost_per_1k_tokens: float = 0.0
    description: str = ""


@dataclass
class TokenBucket:
    capacity: int
    tokens: float
    refill_rate: float  # tokens per second
    last_refill: float = field(default_factory=time.time)

    def consume(self, tokens: int = 1) -> bool:
        self._refill()
        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False

    def _refill(self):
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now

    def time_until_ready(self, tokens: int = 1) -> float:
        self._refill()
        if self.tokens >= tokens:
            return 0.0
        return (tokens - self.tokens) / self.refill_rate


class CircuitBreakerError(Exception):
    """Raised when circuit breaker is open"""


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.last_failure_time: float | None = None
        self.state = "closed"  # closed, open, half-open

    def record_success(self):
        self.failures = 0
        self.state = "closed"

    def record_failure(self):
        self.failures += 1
        self.last_failure_time = time.time()
        if self.failures >= self.failure_threshold:
            self.state = "open"

    def can_execute(self) -> bool:
        if self.state == "closed":
            return True
        if self.state == "open":
            if self.last_failure_time and (time.time() - self.last_failure_time) > self.recovery_timeout:
                self.state = "half-open"
                return True
            return False
        # half-open
        return True


@dataclass
class CostTracker:
    total_tokens: int = 0
    total_cost: float = 0.0
    request_count: int = 0
    by_model: dict[str, dict[str, float]] = field(default_factory=dict)

    def add_usage(self, model: str, tokens: int, cost: float):
        self.total_tokens += tokens
        self.total_cost += cost
        self.request_count += 1
        if model not in self.by_model:
            self.by_model[model] = {"tokens": 0, "cost": 0.0, "requests": 0}
        self.by_model[model]["tokens"] += tokens
        self.by_model[model]["cost"] += cost
        self.by_model[model]["requests"] += 1

    def get_summary(self) -> dict:
        return {
            "total_tokens": self.total_tokens,
            "total_cost": round(self.total_cost, 6),
            "request_count": self.request_count,
            "by_model": {k: {kk: round(vv, 6) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in self.by_model.items()}
        }


class NVIDIANIMProvider:
    """
    NVIDIA NIM Unified Provider Gateway
    - Text Generation: Llama 3.1 70B/405B, Nemotron 3 Ultra
    - TTS: Riva / Parakeet (High-Quality, Multi-Speaker)
    - Video Generation: Omni (Image-to-Video, Text-to-Video)
    - Embeddings: NV-Embed-QA
    """

    # Known NVIDIA NIM Models
    AVAILABLE_MODELS: ClassVar[dict[str, ModelInfo]] = {
        "meta/llama-3.1-70b-instruct": ModelInfo(
            id="meta/llama-3.1-70b-instruct",
            name="Llama 3.1 70B Instruct",
            capabilities=[ModelCapability.TEXT_GENERATION],
            max_tokens=8192,
            cost_per_1k_tokens=0.0009,
            description="Large language model for reasoning, code, creative writing"
        ),
        "meta/llama-3.1-405b-instruct": ModelInfo(
            id="meta/llama-3.1-405b-instruct",
            name="Llama 3.1 405B Instruct",
            capabilities=[ModelCapability.TEXT_GENERATION],
            max_tokens=8192,
            cost_per_1k_tokens=0.0027,
            description="Ultra-large model for complex reasoning"
        ),
        "nvidia/nemotron-3-ultra": ModelInfo(
            id="nvidia/nemotron-3-ultra",
            name="Nemotron 3 Ultra",
            capabilities=[ModelCapability.TEXT_GENERATION],
            max_tokens=4096,
            cost_per_1k_tokens=0.0008,
            description="NVIDIA's flagship reasoning model"
        ),
        "nvidia/parakeet-tdt-1.1b": ModelInfo(
            id="nvidia/parakeet-tdt-1.1b",
            name="Parakeet TDT 1.1B",
            capabilities=[ModelCapability.TTS],
            max_tokens=4096,
            cost_per_1k_tokens=0.0005,
            description="High-quality multi-speaker TTS"
        ),
        "nvidia/riva-tts": ModelInfo(
            id="nvidia/riva-tts",
            name="Riva TTS",
            capabilities=[ModelCapability.TTS],
            max_tokens=4096,
            cost_per_1k_tokens=0.0005,
            description="Riva speech synthesis with multiple voices"
        ),
        "nvidia/omni": ModelInfo(
            id="nvidia/omni",
            name="Omni Video Generation",
            capabilities=[ModelCapability.VIDEO_GENERATION],
            max_tokens=4096,
            cost_per_1k_tokens=0.01,
            description="Image-to-Video and Text-to-Video generation"
        ),
        "nvidia/nv-embed-qa": ModelInfo(
            id="nvidia/nv-embed-qa",
            name="NV-Embed-QA",
            capabilities=[ModelCapability.EMBEDDINGS],
            max_tokens=512,
            cost_per_1k_tokens=0.0001,
            description="High-quality embeddings for QA and retrieval"
        ),
    }

    def __init__(
        self,
        api_key: str | None = None,
        endpoint: str | None = None,
        rate_limit_rps: float = 10.0,
        burst_limit: int = 20,
        timeout: float = 60.0
    ):
        self.api_key = api_key or os.getenv("NVIDIA_API_KEY")
        self.endpoint = endpoint or os.getenv("NIM_ENDPOINT", "https://integrate.api.nvidia.com/v1")

        if not self.api_key:
            raise ValueError("NVIDIA_API_KEY not provided. Set in .env or pass to constructor.")

        # Rate limiting (token bucket)
        self.rate_limiter = TokenBucket(
            capacity=burst_limit,
            tokens=burst_limit,
            refill_rate=rate_limit_rps
        )

        # Circuit breaker
        self.circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60.0)

        # Cost tracking
        self.cost_tracker = CostTracker()

        # HTTP client
        self.client = httpx.AsyncClient(
            base_url=self.endpoint,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            timeout=timeout
        )

        logger.info(f"NVIDIA NIM Provider initialized: {self.endpoint}")

    async def close(self):
        await self.client.aclose()

    async def _wait_for_rate_limit(self, tokens: int = 1):
        """Wait until rate limiter allows request"""
        wait_time = self.rate_limiter.time_until_ready(tokens)
        if wait_time > 0:
            logger.debug(f"Rate limit: waiting {wait_time:.2f}s")
            await asyncio.sleep(wait_time)
        self.rate_limiter.consume(tokens)

    def _check_circuit_breaker(self):
        if not self.circuit_breaker.can_execute():
            raise CircuitBreakerError("Circuit breaker OPEN - too many failures")

    @retry(
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError))
    )
    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        self._check_circuit_breaker()
        await self._wait_for_rate_limit()

        try:
            response = await self.client.request(method, path, **kwargs)
            response.raise_for_status()
            self.circuit_breaker.record_success()
            return response
        except httpx.HTTPStatusError as e:
            self.circuit_breaker.record_failure()
            if e.response.status_code == 429:
                # Rate limited - wait and retry
                retry_after = int(e.response.headers.get("Retry-After", "5"))
                logger.warning(f"Rate limited, waiting {retry_after}s")
                await asyncio.sleep(retry_after)
            raise
        except Exception:
            self.circuit_breaker.record_failure()
            raise

    # ==================== MODEL DISCOVERY ====================

    async def list_models(self, capability: ModelCapability | None = None) -> list[ModelInfo]:
        """List available models, optionally filtered by capability"""
        models = list(self.AVAILABLE_MODELS.values())
        if capability:
            models = [m for m in models if capability in m.capabilities]
        return models

    async def get_model_info(self, model_id: str) -> ModelInfo | None:
        """Get detailed info for a specific model"""
        return self.AVAILABLE_MODELS.get(model_id)

    async def discover_models(self) -> dict[str, list[ModelInfo]]:
        """Discover models grouped by capability"""
        result: dict[str, list[ModelInfo]] = {}
        for cap in ModelCapability:
            result[cap.value] = await self.list_models(cap)
        return result

    # ==================== TEXT GENERATION ====================

    async def generate_text(
        self,
        model: str,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.9,
        stream: bool = False
    ) -> dict[str, Any]:
        """Generate text using NVIDIA NIM LLM"""

        model_info = self.AVAILABLE_MODELS.get(model)
        if not model_info or ModelCapability.TEXT_GENERATION not in model_info.capabilities:
            raise ValueError(f"Model {model} does not support text generation")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": min(max_tokens, model_info.max_tokens),
            "temperature": temperature,
            "top_p": top_p,
            "stream": stream
        }

        response = await self._request("POST", "/chat/completions", json=payload)
        data = response.json()

        # Track usage and cost
        usage = data.get("usage", {})
        prompt_tokens = usage.get("prompt_tokens", 0)
        completion_tokens = usage.get("completion_tokens", 0)
        total_tokens = usage.get("total_tokens", prompt_tokens + completion_tokens)
        cost = (total_tokens / 1000) * model_info.cost_per_1k_tokens
        self.cost_tracker.add_usage(model, total_tokens, cost)

        return {
            "content": data["choices"][0]["message"]["content"],
            "usage": usage,
            "model": model,
            "cost": cost
        }

    async def generate_text_stream(
        self,
        model: str,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        top_p: float = 0.9
    ) -> AsyncIterator[str]:
        """Stream text generation"""
        model_info = self.AVAILABLE_MODELS.get(model)
        if not model_info or ModelCapability.TEXT_GENERATION not in model_info.capabilities:
            raise ValueError(f"Model {model} does not support text generation")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": min(max_tokens, model_info.max_tokens),
            "temperature": temperature,
            "top_p": top_p,
            "stream": True
        }

        await self._wait_for_rate_limit()
        self._check_circuit_breaker()

        async with self.client.stream("POST", "/chat/completions", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                        if chunk["choices"][0]["delta"].get("content"):
                            yield chunk["choices"][0]["delta"]["content"]
                    except json.JSONDecodeError:
                        continue

    # ==================== TTS ====================

    async def text_to_speech(
        self,
        model: str,
        text: str,
        voice: str = "female_1",
        language: str = "en-US",
        speed: float = 1.0,
        format: str = "wav"
    ) -> bytes:
        """Generate speech from text using NVIDIA Riva/Parakeet TTS"""

        model_info = self.AVAILABLE_MODELS.get(model)
        if not model_info or ModelCapability.TTS not in model_info.capabilities:
            raise ValueError(f"Model {model} does not support TTS")

        payload = {
            "model": model,
            "input": text,
            "voice": voice,
            "language": language,
            "speed": speed,
            "response_format": format
        }

        response = await self._request("POST", "/audio/speech", json=payload)

        # Track usage (estimate tokens from text length)
        est_tokens = len(text.split()) * 1.3
        cost = (est_tokens / 1000) * model_info.cost_per_1k_tokens
        self.cost_tracker.add_usage(model, int(est_tokens), cost)

        return response.content

    async def list_tts_voices(self, model: str) -> list[dict[str, str]]:
        """List available voices for TTS model"""
        # This would call NVIDIA's voices endpoint
        # For now return known voices
        return [
            {"id": "female_1", "name": "Female 1", "language": "en-US"},
            {"id": "male_1", "name": "Male 1", "language": "en-US"},
            {"id": "female_2", "name": "Female 2", "language": "en-US"},
            {"id": "male_2", "name": "Male 2", "language": "en-US"},
        ]

    # ==================== VIDEO GENERATION ====================

    async def generate_video(
        self,
        model: str,
        prompt: str,
        image: bytes | None = None,
        duration: int = 5,
        fps: int = 24,
        resolution: str = "720p",
        seed: int | None = None
    ) -> dict[str, Any]:
        """Generate video using NVIDIA Omni"""

        model_info = self.AVAILABLE_MODELS.get(model)
        if not model_info or ModelCapability.VIDEO_GENERATION not in model_info.capabilities:
            raise ValueError(f"Model {model} does not support video generation")

        payload = {
            "model": model,
            "prompt": prompt,
            "duration": duration,
            "fps": fps,
            "resolution": resolution,
        }
        if seed is not None:
            payload["seed"] = seed
        if image:
            import base64
            payload["image"] = base64.b64encode(image).decode()

        response = await self._request("POST", "/video/generations", json=payload)
        data = response.json()

        # Track usage
        cost = model_info.cost_per_1k_tokens  # Video gen is per-request pricing
        self.cost_tracker.add_usage(model, 1000, cost)

        return {
            "video_url": data.get("video_url"),
            "status": data.get("status"),
            "model": model,
            "cost": cost
        }

    # ==================== EMBEDDINGS ====================

    async def create_embeddings(
        self,
        model: str,
        texts: list[str]
    ) -> list[list[float]]:
        """Create embeddings using NV-Embed-QA"""

        model_info = self.AVAILABLE_MODELS.get(model)
        if not model_info or ModelCapability.EMBEDDINGS not in model_info.capabilities:
            raise ValueError(f"Model {model} does not support embeddings")

        payload = {
            "model": model,
            "input": texts
        }

        response = await self._request("POST", "/embeddings", json=payload)
        data = response.json()

        # Track usage
        usage = data.get("usage", {})
        total_tokens = usage.get("total_tokens", sum(len(t.split()) for t in texts))
        cost = (total_tokens / 1000) * model_info.cost_per_1k_tokens
        self.cost_tracker.add_usage(model, total_tokens, cost)

        return [item["embedding"] for item in data["data"]]

    # ==================== UTILITIES ====================

    def get_cost_summary(self) -> dict:
        return self.cost_tracker.get_summary()

    def get_circuit_breaker_state(self) -> str:
        return self.circuit_breaker.state

    async def health_check(self) -> dict[str, Any]:
        """Check provider health"""
        try:
            start = time.time()
            await self._request("GET", "/models")
            latency = time.time() - start
            return {
                "status": "healthy",
                "latency_ms": round(latency * 1000, 2),
                "endpoint": self.endpoint,
                "circuit_breaker": self.circuit_breaker.state
            }
        except httpx.HTTPError as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "endpoint": self.endpoint,
                "circuit_breaker": self.circuit_breaker.state
            }
        except CircuitBreakerError as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "endpoint": self.endpoint,
                "circuit_breaker": self.circuit_breaker.state
            }
        except Exception:  # noqa: BLE001 - health check must catch all exceptions to return status
            return {
                "status": "unhealthy",
                "error": "Unexpected error during health check",
                "endpoint": self.endpoint,
                "circuit_breaker": self.circuit_breaker.state
            }


class ProviderRegistry:
    """Registry for all AI providers"""

    def __init__(self):
        self.providers: dict[ProviderType, Any] = {}
        self.default_provider: ProviderType | None = None

    def register(self, provider_type: ProviderType, provider: Any, is_default: bool = False):
        self.providers[provider_type] = provider
        if is_default or self.default_provider is None:
            self.default_provider = provider_type

    def get(self, provider_type: ProviderType) -> Any | None:
        return self.providers.get(provider_type)

    def get_default(self) -> Any | None:
        if self.default_provider:
            return self.providers.get(self.default_provider)
        return None

    async def health_check_all(self) -> dict[str, dict]:
        results: dict[str, dict] = {}
        for ptype, provider in self.providers.items():
            if hasattr(provider, 'health_check'):
                results[ptype.value] = await provider.health_check()
            else:
                results[ptype.value] = {"status": "unknown", "error": "No health_check method"}
        return results


# ==================== CLI INTERFACE ====================

async def main():
    import argparse

    parser = argparse.ArgumentParser(description="NVIDIA NIM Provider Gateway")
    parser.add_argument("--list-models", action="store_true", help="List available models")
    parser.add_argument("--health-check", action="store_true", help="Run health check")
    parser.add_argument("--generate", type=str, help="Generate text with prompt")
    parser.add_argument("--model", type=str, default="meta/llama-3.1-70b-instruct", help="Model to use")
    parser.add_argument("--cost-summary", action="store_true", help="Show cost summary")

    args = parser.parse_args()

    provider = NVIDIANIMProvider()

    try:
        if args.list_models:
            models = await provider.discover_models()
            for cap, model_list in models.items():
                print(f"\n{cap.upper()}:")
                for m in model_list:
                    print(f"  - {m.id} ({m.name}) - ${m.cost_per_1k_tokens:.4f}/1k tokens")

        elif args.health_check:
            health = await provider.health_check()
            print(json.dumps(health, indent=2))

        elif args.generate:
            result = await provider.generate_text(args.model, args.generate)
            print(f"\nResponse: {result['content']}")
            print(f"Usage: {result['usage']}")
            print(f"Cost: ${result['cost']:.6f}")

        elif args.cost_summary:
            print(json.dumps(provider.get_cost_summary(), indent=2))

        else:
            # Default: show models
            models = await provider.discover_models()
            for cap, model_list in models.items():
                print(f"\n{cap.upper()}:")
                for m in model_list:
                    print(f"  - {m.id} ({m.name})")

    finally:
        await provider.close()


if __name__ == "__main__":
    asyncio.run(main())