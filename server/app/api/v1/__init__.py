from fastapi import APIRouter

from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.vehicles import router as vehicles_router
from app.api.v1.routes.listings import router as listings_router
from app.api.v1.routes.agents import router as agents_router
from app.api.v1.routes.chat import router as chat_router
from app.api.v1.routes.seed import router as seed_router

v1_router = APIRouter(prefix="/api/v1")

v1_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
v1_router.include_router(vehicles_router, prefix="/vehicles", tags=["Vehicles"])
v1_router.include_router(listings_router, prefix="/listings", tags=["Listings"])
v1_router.include_router(agents_router, prefix="/agents", tags=["AI Agents"])
v1_router.include_router(chat_router, prefix="/chat", tags=["Chat"])
v1_router.include_router(seed_router, prefix="/seed", tags=["Database Seed"])
