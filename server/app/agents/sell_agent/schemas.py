from typing import Optional

from pydantic import BaseModel, Field


class VehicleData(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    fuel_type: Optional[str] = None
    body_type: Optional[str] = None
    mileage: Optional[int] = None
    price: Optional[float] = None
    currency: str = "NPR"
    location: Optional[str] = None
    description: Optional[str] = None
    features: list[str] = Field(default_factory=list)
    images: list[str] = Field(default_factory=list)
    condition: Optional[str] = None
    transmission: Optional[str] = None
    color: Optional[str] = None
    engine_capacity: Optional[str] = None
    registration_number: Optional[str] = None
    previous_owners: Optional[int] = None
    maintenance_history: Optional[str] = None


class ListingQualityScore(BaseModel):
    quality_score: float = Field(ge=0, le=100)
    seo_score: float = Field(ge=0, le=100)
    missing_fields: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    completeness: float = Field(ge=0, le=100)


class SellAgentState(BaseModel):
    session_id: str
    user_id: Optional[str] = None
    vehicle_data: VehicleData = Field(default_factory=VehicleData)
    generated_title: Optional[str] = None
    generated_description: Optional[str] = None
    price_suggestion: Optional[float] = None
    quality_score: Optional[ListingQualityScore] = None
    conversation_history: list[dict] = Field(default_factory=list)
