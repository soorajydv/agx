from __future__ import annotations

from dataclasses import dataclass
from typing import Any, AsyncGenerator, Optional
import re
import time

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    BaseMessage,
)
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.embeddings import Embeddings

from app.core.config import settings
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


_embeddings: Embeddings | None = None
_embedding_fallback_active = False


def get_embeddings() -> Embeddings:
    global _embeddings, _embedding_fallback_active
    # Groq and Ollama chat models don't serve the embeddings this index uses, so
    # only probe a vLLM server for embeddings when vLLM is in the provider chain.
    if "vllm" not in settings.llm_provider_list:
        _embedding_fallback_active = True
    if _embeddings is None and not _embedding_fallback_active:
        try:
            import httpx

            with httpx.Client(base_url=settings.vllm_base_url, timeout=5) as client:
                client.get(
                    "/v1/models",
                    headers={
                        "Authorization": f"Bearer {settings.vllm_api_key or 'not-needed'}"
                    },
                )
            _embeddings = OpenAIEmbeddings(
                model="text-embedding-ada-002",
                openai_api_base=f"{settings.vllm_base_url}/v1",
                openai_api_key=settings.vllm_api_key or "not-needed",
            )
        except Exception as e:
            logger.warning("embedding_init_failed", error=str(e))
            _embedding_fallback_active = True
    if _embeddings is None:
        try:
            _embeddings = _SentenceTransformerEmbeddings(settings.embedding_model)
            logger.info("embedding_using_sentence_transformers", model=settings.embedding_model)
        except Exception as e:
            logger.warning("sentence_transformers_unavailable_using_hash", error=str(e))
            _embeddings = _LocalEmbeddings()
    return _embeddings


class _SentenceTransformerEmbeddings(Embeddings):
    """Real semantic embeddings computed locally (CPU) with sentence-transformers."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name, device="cpu")
        get_dim = getattr(self._model, "get_embedding_dimension", None) or getattr(
            self._model, "get_sentence_embedding_dimension"
        )
        dim = get_dim()
        if dim != settings.qdrant_vector_size:
            raise ValueError(
                f"{model_name} produces {dim}-dim vectors, "
                f"but QDRANT vector size is {settings.qdrant_vector_size}"
            )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._model.encode(texts, normalize_embeddings=True).tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        import asyncio

        return await asyncio.to_thread(self.embed_documents, texts)

    async def aembed_query(self, text: str) -> list[float]:
        import asyncio

        return await asyncio.to_thread(self.embed_query, text)


class _LocalEmbeddings(Embeddings):
    """Last-resort placeholder: deterministic hash vectors with no semantic meaning."""
    def __init__(self) -> None:
        self.dimension = settings.qdrant_vector_size

    def _make_vector(self, text: str) -> list[float]:
        import hashlib

        h = hashlib.sha256(text.encode()).digest()
        v = [((h[i % 32] + (b << 4)) % 255) / 255.0 for i, b in enumerate(h * 12)]
        norm = sum(x * x for x in v) ** 0.5 or 1.0
        return [x / norm for x in v[: self.dimension]]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._make_vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._make_vector(text)

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.embed_documents(texts)

    async def aembed_query(self, text: str) -> list[float]:
        return self._make_vector(text)


def _build_langchain_messages(
    messages: list[dict],
) -> list[BaseMessage]:
    result: list[BaseMessage] = []
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if role == "system":
            result.append(SystemMessage(content=content))
        elif role == "assistant":
            result.append(AIMessage(content=content))
        else:
            result.append(HumanMessage(content=content))
    return result


def _count_tokens(text: str) -> int:
    return len(text.split())


def _is_rate_limit(exc: Exception) -> bool:
    return getattr(exc, "status_code", None) == 429 or type(exc).__name__ == "RateLimitError"


def _retry_after_seconds(exc: Exception) -> float | None:
    """Seconds to wait, from a Retry-After header or Groq's
    'Please try again in 1m2.5s / 682.5ms' message."""
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None) or {}
    try:
        if headers.get("retry-after"):
            return float(headers["retry-after"])
    except (TypeError, ValueError):
        pass
    m = re.search(r"try again in ((?:\d+h)?(?:\d+m(?!s))?(?:[\d.]+s)?(?:[\d.]+ms)?)", str(exc))
    if not m or not m.group(1):
        return None
    total = 0.0
    for value, unit in re.findall(r"([\d.]+)(ms|h|m|s)", m.group(1)):
        total += float(value) * {"h": 3600, "m": 60, "s": 1, "ms": 0.001}[unit]
    return total


class _EmptyResponse(Exception):
    """The provider answered but returned no text (a per-request problem,
    e.g. a reasoning model ran out of tokens) - not an outage."""


# Reasoning models spend completion tokens on hidden reasoning before the
# answer; this headroom is added on top of a caller's max_tokens so the
# visible answer still gets the budget the caller asked for.
_REASONING_TOKEN_HEADROOM = 1024


@dataclass
class _Provider:
    name: str
    model: str
    chat: BaseChatModel
    cooldown_until: float = 0.0
    reasoning: bool = False

    def ready(self) -> bool:
        return time.monotonic() >= self.cooldown_until


def _build_providers() -> list[_Provider]:
    """Build the ordered provider chain from settings (LLM_PROVIDERS)."""
    providers: list[_Provider] = []
    common = {
        "temperature": settings.vllm_temperature,
        "max_tokens": settings.vllm_max_tokens,
        "max_retries": 0,  # fail fast and move to the next provider
    }
    for name in settings.llm_provider_list:
        if name == "groq":
            if not settings.groq_api_key:
                logger.warning("llm_provider_skipped", provider="groq", reason="GROQ_API_KEY not set")
                continue
            # GROQ_MODEL may list several models; Groq rate-limits each model
            # separately, so later ones absorb overflow from the first.
            for model in settings.groq_model_list:
                is_reasoning = "gpt-oss" in model
                extra: dict[str, Any] = {}
                if settings.groq_reasoning_effort and is_reasoning:
                    extra["reasoning_effort"] = settings.groq_reasoning_effort
                chat = ChatOpenAI(
                    model=model,
                    base_url=settings.groq_base_url,
                    api_key=settings.groq_api_key.get_secret_value(),
                    timeout=settings.groq_timeout_seconds,
                    **common,
                    **extra,
                )
                providers.append(_Provider("groq", model, chat, reasoning=is_reasoning))
        elif name == "ollama":
            chat = ChatOpenAI(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url,
                api_key="ollama",  # Ollama ignores the key, but the client requires one
                timeout=settings.ollama_timeout_seconds,
                **common,
            )
            providers.append(_Provider("ollama", settings.ollama_model, chat))
        elif name == "vllm":
            chat = ChatOpenAI(
                model=settings.vllm_model,
                base_url=f"{settings.vllm_base_url.rstrip('/')}/v1",
                api_key=settings.vllm_api_key or "not-needed",
                timeout=60,
                **common,
            )
            providers.append(_Provider("vllm", settings.vllm_model, chat))
        else:
            logger.warning("llm_provider_unknown", provider=name)
    logger.info(
        "llm_provider_chain",
        providers=[f"{p.name}:{p.model}" for p in providers] + ["rule-based-fallback"],
    )
    return providers


class LangChainLLMClient:
    """Chat client that tries each configured provider in order (default: Groq,
    then Ollama) and finally falls back to a rule-based reply built from the
    agent's context, so the app keeps working with no LLM reachable."""

    def __init__(self) -> None:
        self._providers: list[_Provider] = _build_providers()
        self._last_model: str | None = None

    @property
    def model(self) -> str:
        if self._last_model:
            return self._last_model
        return self._providers[0].model if self._providers else "fallback"

    def _mark_failed(self, provider: _Provider, exc: Exception) -> None:
        cooldown = float(settings.llm_failure_cooldown_seconds)
        rate_limited = _is_rate_limit(exc)
        if rate_limited:
            # Rate limits clear quickly; wait only as long as the provider asks.
            wait = _retry_after_seconds(exc)
            cooldown = min(max(wait if wait is not None else 5.0, 0.5), cooldown)
        provider.cooldown_until = time.monotonic() + cooldown
        logger.warning(
            "llm_provider_rate_limited" if rate_limited else "llm_provider_failed",
            provider=provider.name,
            model=provider.model,
            error=f"{type(exc).__name__}: {str(exc)[:200]}",
            retry_after_s=round(cooldown, 2),
        )

    @staticmethod
    def _call_kwargs(
        provider: _Provider, temperature: Optional[float], max_tokens: Optional[int]
    ) -> dict[str, Any]:
        kwargs: dict[str, Any] = {}
        if temperature is not None:
            kwargs["temperature"] = temperature
        if max_tokens is not None:
            if provider.reasoning:
                max_tokens += _REASONING_TOKEN_HEADROOM
            kwargs["max_tokens"] = max_tokens
        return kwargs

    async def chat_completion(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict[str, Any]:
        langchain_messages = _build_langchain_messages(messages)

        for provider in self._providers:
            if not provider.ready():
                continue
            kwargs = self._call_kwargs(provider, temperature, max_tokens)
            start = time.monotonic()
            try:
                result = await provider.chat.ainvoke(langchain_messages, **kwargs)
                content = result.content if hasattr(result, "content") else str(result)
                if not content or not str(content).strip():
                    finish = (getattr(result, "response_metadata", None) or {}).get("finish_reason")
                    raise _EmptyResponse(f"empty response (finish_reason={finish})")
            except _EmptyResponse as exc:
                # Not an outage: try the next provider for this request only.
                logger.warning(
                    "llm_provider_empty_response", provider=provider.name, model=provider.model, error=str(exc)
                )
                continue
            except Exception as exc:
                self._mark_failed(provider, exc)
                continue

            elapsed_ms = round((time.monotonic() - start) * 1000, 2)
            usage = getattr(result, "usage_metadata", None) or {}
            prompt_tokens = usage.get("input_tokens") or sum(
                _count_tokens(m.get("content", "")) for m in messages
            )
            completion_tokens = usage.get("output_tokens") or _count_tokens(content)
            self._last_model = provider.model
            logger.info(
                "llm_request",
                provider=provider.name,
                model=provider.model,
                latency_ms=elapsed_ms,
                prompt_tokens=prompt_tokens,
                response_tokens=completion_tokens,
            )
            return {
                "id": f"{provider.name}-completion",
                "object": "chat.completion",
                "model": provider.model,
                "provider": provider.name,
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

        logger.warning("llm_all_providers_unavailable_using_rule_based_fallback")
        return self._fallback_completion(messages)

    async def chat_completion_stream(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        langchain_messages = _build_langchain_messages(messages)

        for provider in self._providers:
            if not provider.ready():
                continue
            kwargs = self._call_kwargs(provider, temperature, max_tokens)
            yielded = False
            try:
                async for chunk in provider.chat.astream(langchain_messages, **kwargs):
                    if chunk.content:
                        yielded = True
                        yield chunk.content
                if yielded:
                    self._last_model = provider.model
                    return
                raise _EmptyResponse("empty response")
            except _EmptyResponse as exc:
                logger.warning(
                    "llm_provider_empty_response", provider=provider.name, model=provider.model, error=str(exc)
                )
                continue
            except Exception as exc:
                self._mark_failed(provider, exc)
                if yielded:
                    # Part of the answer was already sent; switching providers
                    # mid-reply would garble it, so stop here.
                    return

        logger.warning("llm_all_providers_unavailable_using_rule_based_fallback")
        resp = self._fallback_completion(messages)
        yield resp["choices"][0]["message"]["content"]

    def _fallback_completion(self, messages: list[dict]) -> dict[str, Any]:
        user_message = next(
            (
                m.get("content", "")
                for m in reversed(messages)
                if m.get("role") == "user"
            ),
            "",
        )
        system_messages = [
            m.get("content", "")
            for m in messages
            if m.get("role") == "system"
        ]
        context = system_messages[-1] if system_messages else ""
        user_lower = user_message.lower()

        has_color_keywords = re.search(
            r"\b(color|red|blue|black|white|silver|green|yellow|gray|grey|orange|purple|brown|exterior|paint)\b",
            user_lower,
        )

        if has_color_keywords:
            return self._make_response(
                "Vehicle color information is not available in our database. "
                "However, I can help you find vehicles by make, model, budget, fuel type, "
                "body type, or other specifications. What are you looking for?"
            )

        vehicle_entries = self._parse_vehicle_entries(context)

        if not vehicle_entries and not context.startswith("No vehicles found"):
            inventory = self._parse_inventory(context)
            if inventory:
                return self._make_response(self._format_inventory(inventory))
            return self._make_response(
                "I could not find any vehicles matching your criteria. "
                "Please try adjusting your preferences or ask me about available inventory."
            )

        if not vehicle_entries:
            prefs = self._extract_prefs_from_context(context)
            return self._make_response(
                f"No vehicles found matching your criteria{prefs}. "
                "Try a different budget, fuel type, or location."
            )

        prefs = self._extract_prefs_from_context(context)
        is_exact = "ALTERNATIVE" not in context
        requested_make = ""
        make_match = re.search(
            r"user requested '([^']+)'", context
        )
        if make_match:
            requested_make = make_match.group(1)

        lines = []
        if requested_make and not is_exact:
            lines.append(
                f"Unfortunately, {requested_make} vehicles are not available in our current inventory. "
                "Here are some alternatives that match your other preferences:"
            )
        elif requested_make:
            lines.append(
                f"I found {len(vehicle_entries)} {requested_make} vehicles matching your criteria:"
            )
        elif len(vehicle_entries) > 0:
            lines.append(
                f"I found {len(vehicle_entries)} vehicles based on your preferences:"
            )

        for entry in vehicle_entries[:5]:
            lines.append(f"  - {entry}")

        if len(vehicle_entries) > 5:
            lines.append(f"  ... and {len(vehicle_entries) - 5} more")

        lines.append("")
        lines.append(
            "Would you like more details on any of these, or shall I refine the search?"
        )

        return self._make_response("\n".join(lines))

    def _make_response(self, content: str) -> dict[str, Any]:
        return {
            "id": "fallback",
            "object": "chat.completion",
            "model": "fallback",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
            },
        }

    def _parse_vehicle_entries(self, context: str) -> list[str]:
        entries = []
        chunks = re.findall(
            r"<chunk[^>]*id=\"([^\"]+)\"[^>]*>.*?\n(.*?)\n</chunk>",
            context,
            re.DOTALL,
        )
        for chunk_id, body in chunks:
            if chunk_id in ("inventory_summary", "no_results", "no_preferences", "user_preferences"):
                continue
            lines = body.strip().split("\n")
            first = lines[0].strip() if lines else ""
            if re.match(r"\d{4}\s+\w+", first):
                fuel = ""
                mileage = ""
                price = ""
                location = ""
                for line in lines[1:]:
                    line = line.strip()
                    if line.startswith("Fuel:"):
                        fuel = line.split(":", 1)[1].strip()
                    elif line.startswith("Mileage:"):
                        mileage = line.split(":", 1)[1].strip()
                    elif line.startswith("Price:"):
                        price = line.split(":", 1)[1].strip()
                    elif line.startswith("Location:"):
                        location = line.split(":", 1)[1].strip()
                entry = f"{first} | {fuel} | {mileage} | {price} | {location}"
                entries.append(entry)
        return entries

    def _parse_inventory(self, context: str) -> dict | None:
        chunk = re.search(
            r'<chunk\s+id="inventory_summary"[^>]*>.*?Total vehicles: (\d+).*?Makes and counts: (\{.+?\})',
            context,
            re.DOTALL,
        )
        if not chunk:
            return None
        return {
            "total": int(chunk.group(1)),
            "makes": chunk.group(2),
        }

    def _format_inventory(self, inv: dict) -> str:
        parts = [
            f"We currently have {inv['total']} vehicles in our database."
        ]
        if inv["makes"]:
            parts.append(f"Available brands: {inv['makes']}")
        parts.append(
            "Would you like me to help narrow down by budget, fuel type, body type, or location?"
        )
        return "\n".join(parts)

    def _extract_prefs_from_context(self, context: str) -> str:
        pref_match = re.search(
            r'<chunk\s+id="user_preferences"[^>]*>.*?User preferences: (\{.+?\})',
            context,
            re.DOTALL,
        )
        if pref_match:
            return f" ({pref_match.group(1)})"
        return ""

    @property
    def is_available(self) -> bool:
        """True when at least one real LLM provider is configured and not cooling down."""
        return any(p.ready() for p in self._providers)

    async def aclose(self) -> None:
        for p in self._providers:
            p.cooldown_until = 0.0
        self._last_model = None
