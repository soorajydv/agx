from typing import Optional

from pydantic import BaseModel, Field


class BuyAgentRequest(BaseModel):
    session_id: str
    message: str = Field(..., min_length=1, max_length=2000)
    user_preferences: Optional[dict] = None


class BuyAgentResponse(BaseModel):
    session_id: str
    reply: str
    suggestions: list[dict] = Field(default_factory=list)
    reasoning: Optional[str] = None
    llm_available: bool = True


class SellAgentRequest(BaseModel):
    session_id: str
    message: str = Field(..., min_length=1, max_length=2000)
    vehicle_data: Optional[dict] = None


class SellAgentResponse(BaseModel):
    session_id: str
    reply: str
    title_suggestion: Optional[str] = None
    description_suggestion: Optional[str] = None
    price_suggestion: Optional[float] = None
    quality_score: Optional[float] = None
    missing_fields: list[str] = Field(default_factory=list)
    listing_id: Optional[str] = None


class AgentRankingRequest(BaseModel):
    vehicle_ids: list[str] = Field(..., min_length=1, max_length=50)
    preferences: dict = Field(default_factory=dict)


class AgentRankingResponse(BaseModel):
    rankings: list[dict]
    reasoning: Optional[str] = None
