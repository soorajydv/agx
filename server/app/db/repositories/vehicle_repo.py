from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base
from app.db.models.vehicle import Vehicle
from app.db.repositories.base import BaseRepository


class VehicleRepository(BaseRepository[Vehicle]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Vehicle)

    async def search(
        self,
        q: Optional[str] = None,
        make: Optional[str] = None,
        model: Optional[str] = None,
        min_year: Optional[int] = None,
        max_year: Optional[int] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        fuel_type: Optional[str] = None,
        body_type: Optional[str] = None,
        transmission: Optional[str] = None,
        max_mileage: Optional[int] = None,
        location: Optional[str] = None,
        status: str = "available",
        sort_by: str = "price",
        sort_order: str = "asc",
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Vehicle], int]:
        conditions = [Vehicle.status == status]

        if q:
            q_filter = or_(
                Vehicle.make.ilike(f"%{q}%"),
                Vehicle.model.ilike(f"%{q}%"),
                Vehicle.location.ilike(f"%{q}%"),
            )
            conditions.append(q_filter)
        if make:
            conditions.append(Vehicle.make.ilike(f"%{make}%"))
        if model:
            conditions.append(Vehicle.model.ilike(f"%{model}%"))
        if min_year:
            conditions.append(Vehicle.year >= min_year)
        if max_year:
            conditions.append(Vehicle.year <= max_year)
        if min_price:
            conditions.append(Vehicle.price >= min_price)
        if max_price:
            conditions.append(Vehicle.price <= max_price)
        if fuel_type:
            conditions.append(Vehicle.fuel_type.ilike(f"%{fuel_type}%"))
        if body_type:
            conditions.append(Vehicle.body_type.ilike(f"%{body_type}%"))
        if transmission:
            conditions.append(Vehicle.transmission.ilike(f"%{transmission}%"))
        if max_mileage:
            conditions.append(Vehicle.mileage <= max_mileage)
        if location:
            conditions.append(Vehicle.location.ilike(f"%{location}%"))

        count_stmt = select(func.count()).select_from(Vehicle).where(and_(*conditions))
        count_result = await self._session.execute(count_stmt)
        total = count_result.scalar() or 0

        sort_column = getattr(Vehicle, sort_by, Vehicle.price)
        order_func = sort_column.asc if sort_order == "asc" else sort_column.desc

        stmt = (
            select(Vehicle)
            .where(and_(*conditions))
            .order_by(order_func())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        vehicles = list(result.scalars().all())
        return vehicles, total

    async def get_similar(
        self, vehicle_id: UUID, limit: int = 5
    ) -> list[Vehicle]:
        vehicle = await self.get(vehicle_id)
        if not vehicle:
            return []

        or_clauses = [
            Vehicle.make == vehicle.make,
            Vehicle.fuel_type == vehicle.fuel_type,
        ]
        if vehicle.body_type:
            or_clauses.append(Vehicle.body_type == vehicle.body_type)
        if vehicle.transmission:
            or_clauses.append(Vehicle.transmission == vehicle.transmission)

        stmt = (
            select(Vehicle)
            .where(
                and_(
                    Vehicle.id != vehicle_id,
                    Vehicle.status == "available",
                    or_(*or_clauses),
                )
            )
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
