from typing import Optional

from pydantic import BaseModel, Field


class UserPreferences(BaseModel):
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    fuel_type: Optional[str] = None
    make: Optional[str] = None
    model: Optional[str] = None
    body_type: Optional[str] = None
    transmission: Optional[str] = None
    year_min: Optional[int] = None
    year_max: Optional[int] = None
    max_mileage: Optional[int] = None
    location: Optional[str] = None
    usage: Optional[str] = None


class RankedVehicle(BaseModel):
    vehicle_id: str
    score: float = Field(ge=0, le=100)
    reasoning: str
    match_factors: list[str] = Field(default_factory=list)


class BuyAgentState(BaseModel):
    session_id: str
    user_id: Optional[str] = None
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    search_results: list[dict] = Field(default_factory=list)
    rankings: list[RankedVehicle] = Field(default_factory=list)
    conversation_history: list[dict] = Field(default_factory=list)
