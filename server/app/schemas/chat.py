from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str
    content: str
    timestamp: Optional[datetime] = None


class WebSocketMessage(BaseModel):
    type: str
    payload: dict
    session_id: str


class TypingIndicator(BaseModel):
    session_id: str
    is_typing: bool
    agent_type: str
