import json
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from app.websocket.manager import manager
from app.agents.orchestrator import get_orchestrator
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


async def handle_websocket_chat(
    websocket: WebSocket,
    session_id: str,
    agent_type: str,
    user_id: str | None = None,
) -> None:
    await manager.connect(websocket, session_id, agent_type)
    orchestrator = get_orchestrator()

    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)

            if data.get("type") != "message":
                continue

            message = data.get("payload", {}).get("content", "")
            if not message.strip():
                continue

            await manager.send_typing_indicator(session_id, agent_type, True)

            try:
                async def send_chunk(chunk: str) -> None:
                    await manager.send_stream_chunk(session_id, agent_type, chunk)

                if agent_type == "buy":
                    # The buy workflow forwards each token from the configured
                    # provider (Groq, Ollama, or vLLM) as soon as it arrives.
                    result = await orchestrator.process_with_stream(
                        agent_type=agent_type,
                        session_id=session_id,
                        message=message,
                        user_id=user_id,
                        on_chunk=send_chunk,
                    )
                else:
                    result = await orchestrator.process(
                        agent_type=agent_type,
                        session_id=session_id,
                        message=message,
                        user_id=user_id,
                    )
                    reply = result.get("reply", "")
                    if reply:
                        await send_chunk(reply)
                await manager.send_complete(session_id, agent_type, result)
            except Exception as e:
                logger.error(
                    "agent_processing_error",
                    agent_type=agent_type,
                    session_id=session_id,
                    error=str(e),
                )
                await manager.send_error(session_id, agent_type, str(e))
            finally:
                await manager.send_typing_indicator(session_id, agent_type, False)

    except WebSocketDisconnect:
        logger.info("websocket_disconnect", session_id=session_id)
    except Exception as e:
        logger.error("websocket_error", session_id=session_id, error=str(e))
    finally:
        await manager.disconnect(session_id, agent_type)
