"""Sync all vehicles from PostgreSQL into Qdrant for vector search."""

import asyncio
import logging

from app.db.session import get_db
from app.db.repositories.vehicle_repo import VehicleRepository
from app.services.vector_store import vector_store, VectorStoreService
from app.services.llm.langchain_client import get_embeddings

logger = logging.getLogger(__name__)


async def sync_all():
    embedder = get_embeddings()
    if embedder is None:
        logger.error("No embeddings available - cannot sync to Qdrant")
        return

    await vector_store.init()

    async for session in get_db():
        repo = VehicleRepository(session)
        vehicles = await repo.find_all()
        logger.info("Found %d vehicles in PostgreSQL", len(vehicles))

        before = await vector_store.count()
        logger.info("Qdrant has %d vectors before sync", before)

        indexed = 0
        for v in vehicles:
            text = f"{v.year} {v.make} {v.model} {v.fuel_type or ''} {v.description or ''} {' '.join(v.features or [])}"
            vector = await embedder.aembed_query(text)
            payload = {
                "id": str(v.id),
                "make": v.make or "",
                "model": v.model or "",
                "year": v.year or 0,
                "fuel_type": v.fuel_type or "",
                "mileage": v.mileage or 0,
                "price": v.price or 0.0,
                "currency": v.currency or "USD",
                "location": v.location or "",
                "description": (v.description or "")[:500],
                "features": v.features or [],
                "status": v.status or "available",
            }
            await vector_store.upsert_vehicle(str(v.id), vector, payload)
            indexed += 1
            if indexed % 200 == 0:
                logger.info("Indexed %d / %d vehicles", indexed, len(vehicles))

        after = await vector_store.count()
        logger.info(
            "Sync complete: %d indexed, Qdrant now has %d vectors",
            indexed,
            after,
        )
        break


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    asyncio.run(sync_all())
