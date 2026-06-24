from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI

from app.core.config import settings
from app.services.vector_store import vector_store
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    logger.info(
        "application_startup",
        app_name=settings.app_name,
        environment=settings.environment,
    )
    from app.db.session import engine
    from app.services.cache import CacheService

    cache = CacheService()
    await cache.init()

    await vector_store.init()

    if vector_store._client:
        count = await vector_store.count()
        logger.info("vector_store_status", collection=settings.qdrant_collection, points=count)

    yield
    await cache.close()
    await vector_store.close()
    await engine.dispose()
    logger.info("application_shutdown")
