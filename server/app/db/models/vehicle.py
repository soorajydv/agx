import uuid
from typing import TYPE_CHECKING

from sqlalchemy import String, Integer, Float, Text, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.db.models.listing import Listing
    from app.db.models.pricing import PricingHistory


class Vehicle(Base, TimestampMixin):
    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    make: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    model: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    fuel_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    body_type: Mapped[str] = mapped_column(String(50), index=True, nullable=True)
    transmission: Mapped[str] = mapped_column(String(50), index=True, nullable=True)
    mileage: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="NPR", nullable=False)
    location: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    features: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=True)
    images: Mapped[list] = mapped_column(JSONB, default=list, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="available", index=True)

    listings: Mapped[list["Listing"]] = relationship("Listing", back_populates="vehicle")
    pricing_history: Mapped[list["PricingHistory"]] = relationship(
        "PricingHistory", back_populates="vehicle"
    )

    __table_args__ = (
        Index("ix_vehicles_make_model_year", "make", "model", "year"),
        Index("ix_vehicles_price_fuel", "price", "fuel_type"),
        Index("ix_vehicles_location_status", "location", "status"),
    )
