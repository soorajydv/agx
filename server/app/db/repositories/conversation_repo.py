from typing import Optional
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.conversation import AIConversation, AIAgentLog
from app.db.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[AIConversation]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, AIConversation)

    async def get_by_session(self, session_id: str) -> Optional[AIConversation]:
        stmt = select(AIConversation).where(AIConversation.session_id == session_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def append_message(self, conversation_id: UUID, message: dict) -> None:
        conv = await self.get(conversation_id)
        if conv:
            messages = conv.messages or []
            messages.append(message)
            conv.messages = messages
            await self._session.flush()


class AgentLogRepository(BaseRepository[AIAgentLog]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, AIAgentLog)

    async def get_stats(
        self, agent_type: str, limit: int = 100
    ) -> list[AIAgentLog]:
        stmt = (
            select(AIAgentLog)
            .where(AIAgentLog.agent_type == agent_type)
            .order_by(AIAgentLog.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
