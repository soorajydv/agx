from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class VehicleBase(BaseModel):
    make: str = Field(..., min_length=1, max_length=100)
    model: str = Field(..., min_length=1, max_length=100)
    year: int = Field(..., ge=1990, le=2030)
    fuel_type: str = Field(..., max_length=50)
    mileage: int = Field(..., ge=0)
    price: float = Field(..., ge=0)
    currency: str = "NPR"
    location: str = Field(..., max_length=255)
    description: Optional[str] = None
    features: dict = Field(default_factory=dict)
    images: list[str] = Field(default_factory=list)


class VehicleCreate(VehicleBase):
    pass


class VehicleUpdate(BaseModel):
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    fuel_type: Optional[str] = None
    mileage: Optional[int] = None
    price: Optional[float] = None
    location: Optional[str] = None
    description: Optional[str] = None
    features: Optional[dict] = None
    images: Optional[list[str]] = None
    status: Optional[str] = None


class VehicleResponse(VehicleBase):
    id: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VehicleSearchParams(BaseModel):
    q: Optional[str] = None
    make: Optional[str] = None
    model: Optional[str] = None
    min_year: Optional[int] = None
    max_year: Optional[int] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    fuel_type: Optional[str] = None
    max_mileage: Optional[int] = None
    location: Optional[str] = None
    sort_by: str = "price"
    sort_order: str = "asc"
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class PaginatedResponse(BaseModel):
    items: list[VehicleResponse]
    total: int
    limit: int
    offset: int
