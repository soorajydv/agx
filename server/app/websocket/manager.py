import json
from typing import Optional
from fastapi import WebSocket

from app.telemetry.metrics import active_websocket_connections
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    def __init__(self):
        self._connections: dict[str, dict[str, WebSocket]] = {}
        self._sessions: dict[str, str] = {}

    async def connect(
        self, websocket: WebSocket, session_id: str, agent_type: str
    ) -> None:
        await websocket.accept()
        if agent_type not in self._connections:
            self._connections[agent_type] = {}
        self._connections[agent_type][session_id] = websocket
        self._sessions[f"{agent_type}:{session_id}"] = agent_type
        active_websocket_connections.labels(agent_type=agent_type).inc()
        logger.info(
            "websocket_connected",
            session_id=session_id,
            agent_type=agent_type,
        )

    async def disconnect(self, session_id: str, agent_type: str) -> None:
        if agent_type in self._connections:
            self._connections[agent_type].pop(session_id, None)
        self._sessions.pop(f"{agent_type}:{session_id}", None)
        active_websocket_connections.labels(agent_type=agent_type).dec()
        logger.info(
            "websocket_disconnected",
            session_id=session_id,
            agent_type=agent_type,
        )

    async def send_message(
        self, session_id: str, agent_type: str, message: dict
    ) -> bool:
        websocket = self._connections.get(agent_type, {}).get(session_id)
        if websocket:
            await websocket.send_json(message)
            return True
        return False

    async def send_stream_chunk(
        self, session_id: str, agent_type: str, chunk: str
    ) -> None:
        await self.send_message(session_id, agent_type, {
            "type": "stream_chunk",
            "payload": {"content": chunk},
            "session_id": session_id,
        })

    async def send_typing_indicator(
        self, session_id: str, agent_type: str, is_typing: bool
    ) -> None:
        await self.send_message(session_id, agent_type, {
            "type": "typing",
            "payload": {"is_typing": is_typing},
            "session_id": session_id,
        })

    async def send_complete(
        self, session_id: str, agent_type: str, data: dict
    ) -> None:
        await self.send_message(session_id, agent_type, {
            "type": "complete",
            "payload": data,
            "session_id": session_id,
        })

    async def send_error(
        self, session_id: str, agent_type: str, error: str
    ) -> None:
        await self.send_message(session_id, agent_type, {
            "type": "error",
            "payload": {"message": error},
            "session_id": session_id,
        })

    def is_connected(self, session_id: str, agent_type: str) -> bool:
        return session_id in self._connections.get(agent_type, {})


manager = ConnectionManager()
