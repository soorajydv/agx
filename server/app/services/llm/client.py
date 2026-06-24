import json
import time
from typing import Any, AsyncGenerator, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import settings
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


class LLMConnectionError(ConnectionError):
    """Raised when the LLM backend (vLLM) is unreachable."""


class LLMResponseError(RuntimeError):
    """Raised when the LLM returns an unexpected or error response."""


class LLMClient:
    """LLM client for a vLLM OpenAI-compatible API with a local fallback.

    vLLM remains the preferred backend. When it is unreachable and fallback is
    enabled, the app returns deterministic marketplace guidance so CPU-only and
    macOS development environments continue to work.
    """

    def __init__(self) -> None:
        self.base_url = settings.vllm_base_url.rstrip("/")
        self.api_key = settings.vllm_api_key
        self.model = settings.vllm_model
        self.max_tokens = settings.vllm_max_tokens
        self.temperature = settings.vllm_temperature
        self.allow_local_fallback = settings.llm_allow_local_fallback
        self._fallback_active = False
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._fallback_active:
            return self._client or httpx.AsyncClient()
        if self._client is None:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}" if self.api_key else "",
            }
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=httpx.Timeout(60.0, connect=10.0),
                limits=httpx.Limits(max_keepalive_connections=5, max_connections=20),
            )
            try:
                resp = await self._client.get("/models", timeout=httpx.Timeout(5.0))
                resp.raise_for_status()
                logger.info("vllm_connected", base_url=self.base_url, model=self.model)
            except httpx.HTTPError as exc:
                await self.aclose()
                if self.allow_local_fallback:
                    self._fallback_active = True
                    logger.warning(
                        "vllm_unavailable_using_local_fallback",
                        base_url=self.base_url,
                        error=str(exc),
                    )
                    return self._client or httpx.AsyncClient()
                raise LLMConnectionError(
                    f"Cannot reach vLLM at {self.base_url}: {exc}"
                ) from exc
        return self._client

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(httpx.RequestError),
        reraise=True,
    )
    async def chat_completion(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
            "stream": False,
        }
        if self._fallback_active:
            return self._local_completion(messages)
        client = await self._get_client()
        if self._fallback_active:
            return self._local_completion(messages)

        start = time.monotonic()
        try:
            response = await client.post("/chat/completions", json=payload)
            elapsed = (time.monotonic() - start) * 1000
            response.raise_for_status()
            result = response.json()
        except httpx.RequestError as exc:
            elapsed = (time.monotonic() - start) * 1000
            logger.error("llm_request_failed", latency_ms=round(elapsed, 2), error=str(exc))
            if self.allow_local_fallback:
                self._fallback_active = True
                logger.warning("llm_request_using_local_fallback", error=str(exc))
                return self._local_completion(messages)
            raise LLMConnectionError(f"vLLM request failed: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            elapsed = (time.monotonic() - start) * 1000
            logger.error(
                "llm_http_error",
                latency_ms=round(elapsed, 2),
                status_code=exc.response.status_code,
                body=exc.response.text[:500],
            )
            if self.allow_local_fallback:
                self._fallback_active = True
                logger.warning(
                    "llm_http_error_using_local_fallback",
                    status_code=exc.response.status_code,
                )
                return self._local_completion(messages)
            raise LLMResponseError(
                f"vLLM returned {exc.response.status_code}: {exc.response.text[:200]}"
            ) from exc

        usage = result.get("usage", {})
        logger.info(
            "llm_request",
            model=self.model,
            latency_ms=round(elapsed, 2),
            prompt_tokens=usage.get("prompt_tokens", 0),
            response_tokens=usage.get("completion_tokens", 0),
        )
        return result

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=1, max=5),
        retry=retry_if_exception_type(httpx.RequestError),
        reraise=True,
    )
    async def chat_completion_stream(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature if temperature is not None else self.temperature,
            "max_tokens": max_tokens if max_tokens is not None else self.max_tokens,
            "stream": True,
        }
        if self._fallback_active:
            for token in self._local_completion(messages)["choices"][0]["message"]["content"].split(" "):
                yield token + " "
            return
        client = await self._get_client()
        if self._fallback_active:
            for token in self._local_completion(messages)["choices"][0]["message"]["content"].split(" "):
                yield token + " "
            return

        try:
            async with client.stream("POST", "/chat/completions", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:].strip()
                        if data and data != "[DONE]":
                            yield data
        except httpx.RequestError as exc:
            logger.error("llm_stream_failed", error=str(exc))
            if self.allow_local_fallback:
                self._fallback_active = True
                for token in self._local_completion(messages)["choices"][0]["message"]["content"].split(" "):
                    yield token + " "
                return
            raise LLMConnectionError(f"vLLM stream failed: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            logger.error(
                "llm_stream_http_error",
                status_code=exc.response.status_code,
                body=exc.response.text[:500],
            )
            if self.allow_local_fallback:
                self._fallback_active = True
                for token in self._local_completion(messages)["choices"][0]["message"]["content"].split(" "):
                    yield token + " "
                return
            raise LLMResponseError(
                f"vLLM returned {exc.response.status_code}: {exc.response.text[:200]}"
            ) from exc

    async def aclose(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    def _local_completion(self, messages: list[dict]) -> dict[str, Any]:
        user_message = next(
            (m.get("content", "") for m in reversed(messages) if m.get("role") == "user"),
            "",
        )
        context = "\n".join(
            m.get("content", "") for m in messages if m.get("role") == "system"
        )
        system_text = context.lower()

        if "sell" in system_text or "listing" in system_text:
            content = self._local_sell_reply(context, user_message)
        else:
            content = self._local_buy_reply(context, user_message)

        prompt_tokens = sum(len(str(m.get("content", "")).split()) for m in messages)
        completion_tokens = len(content.split())
        logger.info(
            "local_llm_fallback_response",
            prompt_tokens=prompt_tokens,
            response_tokens=completion_tokens,
        )
        return {
            "id": "local-fallback",
            "object": "chat.completion",
            "model": "local-fallback",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
        }

    def _local_buy_reply(self, context: str, user_message: str) -> str:
        vehicle_lines = [
            line.strip("- ")
            for line in context.splitlines()
            if line.strip().startswith("- ")
        ][:3]
        if vehicle_lines:
            recommendations = "\n".join(f"- {line}" for line in vehicle_lines)
            return (
                "Here are the strongest matches I found based on your request:\n"
                f"{recommendations}\n\n"
                "I would shortlist these by total condition, service history, ownership count, "
                "and a fresh inspection before you negotiate."
            )
        return (
            "I can help with that. Share your budget, preferred fuel type, body style, "
            "location, and any must-have features, and I will narrow the search into a practical shortlist."
        )

    def _local_sell_reply(self, context: str, user_message: str) -> str:
        if "make:" in context.lower() and "model:" in context.lower():
            return (
                "I have enough detail to start shaping the listing. I would lead with the exact make, "
                "model, year, mileage, location, and a clear price, then add ownership history, service "
                "records, condition notes, and standout features. Clean photos from all sides will help it sell faster."
            )
        return (
            "Tell me the vehicle make, model, year, mileage, fuel type, transmission, location, "
            "asking price, ownership history, and condition. I will turn that into a polished listing."
        )
