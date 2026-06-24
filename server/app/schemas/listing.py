from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ListingCreate(BaseModel):
    vehicle_id: str
    title: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    price_suggestion: Optional[float] = None


class ListingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    quality_score: Optional[float] = None
    seo_score: Optional[float] = None
    price_suggestion: Optional[float] = None


class ListingResponse(BaseModel):
    id: str
    user_id: str
    vehicle_id: str
    title: str
    description: Optional[str]
    status: str
    quality_score: float
    seo_score: float
    price_suggestion: Optional[float]
    created_at: datetime
    updated_at: datetime
    vehicle: Optional[dict] = None

    class Config:
        from_attributes = True


class ListingQualityResponse(BaseModel):
    quality_score: float
    seo_score: float
    missing_fields: list[str]
    suggestions: list[str]
