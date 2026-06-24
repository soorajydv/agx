from __future__ import annotations

from typing import Any
from uuid import UUID

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    Range,
    SearchParams,
)

from app.core.config import settings
from app.telemetry.logger import get_logger
from app.telemetry.metrics import (
    vector_search_duration_seconds,
    vector_indexed_total,
)

logger = get_logger(__name__)


class VectorStoreService:
    def __init__(self) -> None:
        self._client: AsyncQdrantClient | None = None
        self._collection = settings.qdrant_collection
        self._vector_size = settings.qdrant_vector_size

    async def init(self) -> None:
        try:
            self._client = AsyncQdrantClient(
                host=settings.qdrant_host,
                port=settings.qdrant_port,
                timeout=10,
            )
            await self._client.get_collections()
            logger.info("qdrant_connected", host=settings.qdrant_host)
            await self._ensure_collection()
        except Exception as e:
            logger.warning("qdrant_connection_failed", error=str(e))
            self._client = None

    async def _ensure_collection(self) -> None:
        collections = await self._client.get_collections()
        names = [c.name for c in collections.collections]
        if self._collection not in names:
            await self._client.create_collection(
                collection_name=self._collection,
                vectors_config=VectorParams(
                    size=self._vector_size,
                    distance=Distance.COSINE,
                ),
            )
            logger.info("qdrant_collection_created", collection=self._collection)

    async def upsert_vehicle(
        self, vehicle_id: str, vector: list[float], payload: dict[str, Any]
    ) -> None:
        if not self._client:
            return
        await self._client.upsert(
            collection_name=self._collection,
            points=[
                PointStruct(
                    id=vehicle_id,
                    vector=vector,
                    payload=payload,
                )
            ],
        )

    async def upsert_vehicles_batch(
        self, points: list[PointStruct]
    ) -> None:
        if not self._client or not points:
            return
        await self._client.upsert(
            collection_name=self._collection,
            points=points,
        )

    async def search_similar(
        self,
        vector: list[float],
        filters: dict[str, Any] | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        if not self._client:
            return []

        qdrant_filter = None
        if filters:
            conditions = []
            for key, value in filters.items():
                if isinstance(value, dict):
                    if "gte" in value or "lte" in value:
                        conditions.append(
                            FieldCondition(
                                key=key,
                                range=Range(
                                    gte=value.get("gte"),
                                    lte=value.get("lte"),
                                ),
                            )
                        )
                else:
                    conditions.append(
                        FieldCondition(
                            key=key,
                            match=MatchValue(value=value),
                        )
                    )
            if conditions:
                qdrant_filter = Filter(must=conditions)

        import time
        start = time.monotonic()
        results = await self._client.query_points(
            collection_name=self._collection,
            query=vector,
            query_filter=qdrant_filter,
            limit=limit,
            with_payload=True,
            search_params=SearchParams(hnsw_ef=128, exact=False),
        )
        elapsed = (time.monotonic() - start) * 1000
        vector_search_duration_seconds.labels(search_type="similarity").observe(elapsed / 1000)

        return [
            {
                "id": p.id,
                "score": p.score,
                **p.payload,
            }
            for p in results.points
        ]

    async def search_by_text(
        self,
        text: str,
        filters: dict[str, Any] | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        from app.services.llm.langchain_client import get_embeddings

        embedder = get_embeddings()
        if embedder is None:
            return []
        vector = await embedder.aembed_query(text)
        return await self.search_similar(vector, filters=filters, limit=limit)

    async def delete_vehicle(self, vehicle_id: str) -> None:
        if not self._client:
            return
        await self._client.delete(
            collection_name=self._collection,
            points_selector=[vehicle_id],
        )

    async def count(self) -> int:
        if not self._client:
            return 0
        result = await self._client.count(
            collection_name=self._collection,
            exact=True,
        )
        return result.count

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None


vector_store = VectorStoreService()
