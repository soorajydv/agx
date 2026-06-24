from __future__ import annotations

from typing import Any, AsyncGenerator, Optional
from datetime import datetime
import re

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
    BaseMessage,
)
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import RunnableConfig

from app.core.config import settings
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


_embeddings: Embeddings | None = None
_embedding_fallback_active = False


def get_embeddings() -> Embeddings:
    global _embeddings, _embedding_fallback_active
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
        _embeddings = _LocalEmbeddings()
    return _embeddings


class _LocalEmbeddings(Embeddings):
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


class LangChainLLMClient:
    def __init__(self) -> None:
        self.base_url = settings.vllm_base_url.rstrip("/")
        self.api_key = settings.vllm_api_key or "not-needed"
        self.model = settings.vllm_model
        self.max_tokens = settings.vllm_max_tokens
        self.temperature = settings.vllm_temperature
        self._chat: BaseChatModel | None = None
        self._fallback_active = False

    def _get_chat(self) -> BaseChatModel | None:
        if self._fallback_active:
            return None

        if self._chat is None:
            self._chat = ChatOpenAI(
                model=self.model,
                openai_api_base=f"{self.base_url}/v1",
                api_key=self.api_key,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                timeout=60,
                max_retries=2,
                streaming=True,
            )
            try:
                import httpx

                with httpx.Client(
                    base_url=self.base_url, timeout=5
                ) as client:
                    resp = client.get(
                        "/v1/models",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                    )
                    resp.raise_for_status()
                logger.info(
                    "vllm_langchain_connected",
                    base_url=self.base_url,
                    model=self.model,
                )
            except Exception as exc:
                self._fallback_active = True
                logger.warning("vllm_unavailable", error=str(exc))
        return self._chat

    async def chat_completion(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> dict[str, Any]:
        if self._fallback_active:
            return self._fallback_completion(messages)

        chat = self._get_chat()
        if chat is None:
            return self._fallback_completion(messages)

        langchain_messages = _build_langchain_messages(messages)
        config = RunnableConfig(callbacks=None)

        try:
            result = await chat.ainvoke(
                langchain_messages,
                config=config,
            )
        except Exception as exc:
            logger.error("langchain_llm_failed", error=str(exc))
            self._fallback_active = True
            return self._fallback_completion(messages)

        content = result.content if hasattr(result, "content") else str(result)

        prompt_tokens = sum(
            _count_tokens(m.get("content", "")) for m in messages
        )
        completion_tokens = _count_tokens(content)

        logger.info(
            "langchain_llm_request",
            model=self.model,
            latency_ms=round(
                (datetime.now() - datetime.now()).total_seconds() * 1000, 2
            ),
            prompt_tokens=prompt_tokens,
            response_tokens=completion_tokens,
        )

        return {
            "id": "langchain-completion",
            "object": "chat.completion",
            "model": self.model,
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

    async def chat_completion_stream(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        if self._fallback_active:
            resp = self._fallback_completion(messages)
            yield resp["choices"][0]["message"]["content"]
            return

        chat = self._get_chat()
        if chat is None:
            resp = self._fallback_completion(messages)
            yield resp["choices"][0]["message"]["content"]
            return

        langchain_messages = _build_langchain_messages(messages)

        try:
            async for chunk in chat.astream(langchain_messages):
                if chunk.content:
                    yield chunk.content
        except Exception as exc:
            logger.error("langchain_llm_stream_failed", error=str(exc))
            self._fallback_active = True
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
        return not self._fallback_active and self._chat is not None

    async def aclose(self) -> None:
        self._chat = None
        self._fallback_active = False
