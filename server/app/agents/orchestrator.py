from __future__ import annotations

from typing import Any, AsyncGenerator, Awaitable, Callable

from app.agents.buy_agent.workflow import BuyAgentGraph
from app.agents.sell_agent.workflow import SellAgentGraph
from app.services.llm.langchain_client import LangChainLLMClient
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


_orchestrator: AgentOrchestrator | None = None


def get_orchestrator() -> AgentOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = AgentOrchestrator()
    return _orchestrator


class AgentOrchestrator:
    def __init__(self) -> None:
        self._llm_client = LangChainLLMClient()
        self._agents: dict[str, BuyAgentGraph | SellAgentGraph] = {}

    def _get_agent(self, agent_type: str) -> BuyAgentGraph | SellAgentGraph:
        if agent_type not in self._agents:
            if agent_type == "buy":
                self._agents[agent_type] = BuyAgentGraph(self._llm_client)
            elif agent_type == "sell":
                self._agents[agent_type] = SellAgentGraph(self._llm_client)
            else:
                raise ValueError(f"Unknown agent type: {agent_type}")
        return self._agents[agent_type]

    async def process(
        self,
        agent_type: str,
        session_id: str,
        message: str,
        user_id: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        agent = self._get_agent(agent_type)
        logger.info(
            "agent_process",
            agent_type=agent_type,
            session_id=session_id,
            message_length=len(message),
        )
        return await agent.process(session_id, message, user_id, **kwargs)

    async def process_stream(
        self,
        agent_type: str,
        session_id: str,
        message: str,
        user_id: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        agent = self._get_agent(agent_type)
        async for chunk in agent.process_stream(session_id, message, user_id, **kwargs):
            yield chunk

    async def process_with_stream(
        self,
        agent_type: str,
        session_id: str,
        message: str,
        on_chunk: Callable[[str], Awaitable[None]],
        user_id: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        agent = self._get_agent(agent_type)
        if agent_type == "buy":
            return await agent.process_with_stream(
                session_id, message, on_chunk, user_id, **kwargs
            )
        return await agent.process(session_id, message, user_id, **kwargs)
