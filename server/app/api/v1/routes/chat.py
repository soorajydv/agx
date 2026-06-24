from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends

from app.websocket.handlers import handle_websocket_chat
from app.core.dependencies import websocket_auth
from app.telemetry.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.websocket("/ws/{agent_type}/{session_id}")
async def websocket_chat(
    websocket: WebSocket,
    agent_type: str,
    session_id: str,
):
    if agent_type not in ("buy", "sell"):
        await websocket.close(code=4000, reason="Invalid agent type")
        return

    user = await websocket_auth(websocket)
    user_id = user.sub if user else None

    await handle_websocket_chat(
        websocket=websocket,
        session_id=session_id,
        agent_type=agent_type,
        user_id=user_id,
    )
