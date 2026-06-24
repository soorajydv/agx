from enum import Enum
from typing import TypedDict, Optional


class AgentType(str, Enum):
    BUY = "buy"
    SELL = "sell"
    PRICE_PREDICTOR = "price_predictor"
    FRAUD_DETECTION = "fraud_detection"
    IMAGE_INSPECTION = "image_inspection"
    RECOMMENDATION = "recommendation"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class WebSocketEventType(str, Enum):
    MESSAGE = "message"
    STREAM_CHUNK = "stream_chunk"
    TYPING = "typing"
    COMPLETE = "complete"
    ERROR = "error"


class AgentRequest(TypedDict):
    session_id: str
    agent_type: AgentType
    message: str
    user_id: Optional[str]


class AgentResponse(TypedDict):
    session_id: str
    reply: str
    suggestions: list
    metadata: dict


class VehiclePreference(TypedDict, total=False):
    budget_min: float
    budget_max: float
    fuel_type: str
    make: str
    model: str
    year_min: int
    year_max: int
    max_mileage: int
    location: str


class ListingData(TypedDict, total=False):
    make: str
    model: str
    year: int
    fuel_type: str
    mileage: int
    price: float
    location: str
    description: str
    features: list
    images: list


class ServiceHealth(TypedDict):
    service: str
    status: str
    version: str
    uptime: float
