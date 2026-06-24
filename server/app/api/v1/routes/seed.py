from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.core.dependencies import get_db_session, get_current_user
from app.core.security import TokenPayload
from app.db.seed_data import seed_database
from app.telemetry.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


class SeedResponse(BaseModel):
    status: str
    users: int = 0
    vehicles: int = 0
    listings: int = 0
    conversations: int = 0
    test_credentials: dict = Field(default_factory=dict)
    message: str = ""


class SeedRequest(BaseModel):
    vehicle_count: int = Field(default=200, ge=10, le=500, description="Number of vehicles to generate")


@router.post("/database", response_model=SeedResponse)
async def seed_database_endpoint(
    body: SeedRequest = Body(default=SeedRequest()),
    db: AsyncSession = Depends(get_db_session),
    _: TokenPayload = Depends(get_current_user),
):
    if _.role not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail="Only admins can seed the database")

    logger.info(
        "seeding_database",
        vehicle_count=body.vehicle_count,
        requested_by=_.sub,
    )

    try:
        result = await seed_database(db, vehicle_count=body.vehicle_count)
        return SeedResponse(
            status=result.get("status", "seeded"),
            users=result.get("users", 0),
            vehicles=result.get("vehicles", 0),
            listings=result.get("listings", 0),
            conversations=result.get("conversations", 0),
            test_credentials=result.get("test_credentials", {}),
            message=f"Database seeded successfully with {result.get('vehicles', 0)} vehicles",
        )
    except Exception as e:
        logger.error("seed_failed", error=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Seeding failed: {str(e)}")


@router.post("/quick", response_model=SeedResponse)
async def seed_quick(
    db: AsyncSession = Depends(get_db_session),
):
    try:
        result = await seed_database(db, vehicle_count=50)
        return SeedResponse(
            status=result.get("status", "seeded"),
            users=result.get("users", 0),
            vehicles=result.get("vehicles", 0),
            listings=result.get("listings", 0),
            conversations=result.get("conversations", 0),
            test_credentials=result.get("test_credentials", {}),
            message="Quick seed completed with 50 vehicles",
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Seeding failed: {str(e)}")
