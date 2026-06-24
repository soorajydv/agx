from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.listing import ListingCreate, ListingUpdate, ListingResponse
from app.core.dependencies import get_listing_repo, get_current_user
from app.core.security import TokenPayload
from app.db.repositories.listing_repo import ListingRepository

router = APIRouter()


@router.post("/", response_model=ListingResponse, status_code=status.HTTP_201_CREATED)
async def create_listing(
    body: ListingCreate,
    repo: ListingRepository = Depends(get_listing_repo),
    current_user: TokenPayload = Depends(get_current_user),
):
    from uuid import UUID
    listing = await repo.create(
        user_id=UUID(current_user.sub),
        vehicle_id=UUID(body.vehicle_id),
        title=body.title,
        description=body.description,
        price_suggestion=body.price_suggestion,
    )
    return ListingResponse(
        id=str(listing.id),
        user_id=str(listing.user_id),
        vehicle_id=str(listing.vehicle_id),
        title=listing.title,
        description=listing.description,
        status=listing.status,
        quality_score=listing.quality_score,
        seo_score=listing.seo_score,
        price_suggestion=listing.price_suggestion,
        created_at=listing.created_at,
        updated_at=listing.updated_at,
    )


@router.get("/{listing_id}", response_model=ListingResponse)
async def get_listing(
    listing_id: str,
    repo: ListingRepository = Depends(get_listing_repo),
):
    from uuid import UUID
    listing = await repo.get_with_relations(UUID(listing_id))
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    return ListingResponse(
        id=str(listing.id),
        user_id=str(listing.user_id),
        vehicle_id=str(listing.vehicle_id),
        title=listing.title,
        description=listing.description,
        status=listing.status,
        quality_score=listing.quality_score,
        seo_score=listing.seo_score,
        price_suggestion=listing.price_suggestion,
        created_at=listing.created_at,
        updated_at=listing.updated_at,
        vehicle={
            "id": str(listing.vehicle.id),
            "make": listing.vehicle.make,
            "model": listing.vehicle.model,
            "year": listing.vehicle.year,
            "price": listing.vehicle.price,
        } if listing.vehicle else None,
    )


@router.patch("/{listing_id}", response_model=ListingResponse)
async def update_listing(
    listing_id: str,
    body: ListingUpdate,
    repo: ListingRepository = Depends(get_listing_repo),
    _=Depends(get_current_user),
):
    from uuid import UUID
    listing = await repo.update(
        UUID(listing_id), **body.model_dump(exclude_none=True)
    )
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    return ListingResponse(
        id=str(listing.id),
        user_id=str(listing.user_id),
        vehicle_id=str(listing.vehicle_id),
        title=listing.title,
        description=listing.description,
        status=listing.status,
        quality_score=listing.quality_score,
        seo_score=listing.seo_score,
        price_suggestion=listing.price_suggestion,
        created_at=listing.created_at,
        updated_at=listing.updated_at,
    )
