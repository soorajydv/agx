from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator

from app.services.llm.client import LLMClient
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


class BaseAgent(ABC):
    def __init__(self, llm_client: LLMClient | None = None):
        self._llm = llm_client or LLMClient()
        self._system_prompt = self._get_system_prompt()

    @abstractmethod
    def _get_system_prompt(self) -> str:
        ...

    @abstractmethod
    async def process(
        self, session_id: str, message: str, user_id: str | None = None, **kwargs: Any
    ) -> dict[str, Any]:
        ...

    async def process_stream(
        self, session_id: str, message: str, user_id: str | None = None, **kwargs: Any
    ) -> AsyncGenerator[str, None]:
        messages = await self._build_messages(session_id, message, user_id, **kwargs)
        async for chunk in self._llm.chat_completion_stream(messages):
            yield chunk

    async def _build_messages(
        self, session_id: str, message: str, user_id: str | None = None, **kwargs: Any
    ) -> list[dict]:
        return [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": message},
        ]

    async def _llm_call(
        self, messages: list[dict], **kwargs: Any
    ) -> tuple[str, dict]:
        result = await self._llm.chat_completion(messages, **kwargs)
        choice = result["choices"][0]
        content = choice["message"]["content"]
        usage = result.get("usage", {})
        token_info = {
            "prompt_tokens": usage.get("prompt_tokens", 0),
            "response_tokens": usage.get("completion_tokens", 0),
        }
        return content, token_info
