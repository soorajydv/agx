from fastapi import APIRouter, Depends, HTTPException, status, Query

from app.schemas.vehicle import (
    VehicleCreate,
    VehicleUpdate,
    VehicleResponse,
    VehicleSearchParams,
    PaginatedResponse,
)
from app.core.dependencies import get_vehicle_repo, get_cache_service, get_optional_user
from app.db.repositories.vehicle_repo import VehicleRepository
from app.services.cache import CacheService

router = APIRouter()


@router.get("/search", response_model=PaginatedResponse)
async def search_vehicles(
    params: VehicleSearchParams = Depends(),
    repo: VehicleRepository = Depends(get_vehicle_repo),
    cache: CacheService = Depends(get_cache_service),
):
    cache_key = f"vehicle_search:{params.model_dump_json()}"
    cached = await cache.get(cache_key)
    if cached:
        return PaginatedResponse(**cached)

    vehicles, total = await repo.search(**params.model_dump())
    items = [
        VehicleResponse(
            id=str(v.id),
            make=v.make,
            model=v.model,
            year=v.year,
            fuel_type=v.fuel_type,
            mileage=v.mileage,
            price=v.price,
            currency=v.currency,
            location=v.location,
            description=v.description,
            features=v.features or {},
            images=v.images or [],
            status=v.status,
            created_at=v.created_at,
            updated_at=v.updated_at,
        )
        for v in vehicles
    ]
    result = PaginatedResponse(
        items=[i.model_dump(mode="json") for i in items],
        total=total,
        limit=params.limit,
        offset=params.offset,
    )
    await cache.set(cache_key, result.model_dump(mode="json"))
    return result


@router.get("/{vehicle_id}", response_model=VehicleResponse)
async def get_vehicle(
    vehicle_id: str,
    repo: VehicleRepository = Depends(get_vehicle_repo),
):
    from uuid import UUID
    vehicle = await repo.get(UUID(vehicle_id))
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    return VehicleResponse(
        id=str(vehicle.id),
        make=vehicle.make,
        model=vehicle.model,
        year=vehicle.year,
        fuel_type=vehicle.fuel_type,
        mileage=vehicle.mileage,
        price=vehicle.price,
        currency=vehicle.currency,
        location=vehicle.location,
        description=vehicle.description,
        features=vehicle.features or {},
        images=vehicle.images or [],
        status=vehicle.status,
        created_at=vehicle.created_at,
        updated_at=vehicle.updated_at,
    )


@router.post("/", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
async def create_vehicle(
    body: VehicleCreate,
    repo: VehicleRepository = Depends(get_vehicle_repo),
    _=Depends(get_optional_user),
):
    vehicle = await repo.create(**body.model_dump())
    return VehicleResponse(
        id=str(vehicle.id),
        make=vehicle.make,
        model=vehicle.model,
        year=vehicle.year,
        fuel_type=vehicle.fuel_type,
        mileage=vehicle.mileage,
        price=vehicle.price,
        currency=vehicle.currency,
        location=vehicle.location,
        description=vehicle.description,
        features=vehicle.features or {},
        images=vehicle.images or [],
        status=vehicle.status,
        created_at=vehicle.created_at,
        updated_at=vehicle.updated_at,
    )


@router.patch("/{vehicle_id}", response_model=VehicleResponse)
async def update_vehicle(
    vehicle_id: str,
    body: VehicleUpdate,
    repo: VehicleRepository = Depends(get_vehicle_repo),
    _=Depends(get_optional_user),
):
    from uuid import UUID
    vehicle = await repo.update(UUID(vehicle_id), **body.model_dump(exclude_none=True))
    if not vehicle:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vehicle not found")
    return VehicleResponse(
        id=str(vehicle.id),
        make=vehicle.make,
        model=vehicle.model,
        year=vehicle.year,
        fuel_type=vehicle.fuel_type,
        mileage=vehicle.mileage,
        price=vehicle.price,
        currency=vehicle.currency,
        location=vehicle.location,
        description=vehicle.description,
        features=vehicle.features or {},
        images=vehicle.images or [],
        status=vehicle.status,
        created_at=vehicle.created_at,
        updated_at=vehicle.updated_at,
    )
