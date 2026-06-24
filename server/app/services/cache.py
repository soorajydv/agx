from typing import Any, Optional
import json

import redis.asyncio as aioredis

from app.core.config import settings
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


class CacheService:
    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None

    async def init(self) -> None:
        try:
            self._redis = aioredis.from_url(
                str(settings.redis_dsn),
                encoding="utf-8",
                decode_responses=True,
            )
            await self._redis.ping()
            logger.info("redis_connected")
        except Exception as e:
            logger.warning("redis_connection_failed", error=str(e))
            self._redis = None

    async def get(self, key: str) -> Optional[Any]:
        if not self._redis:
            return None
        try:
            value = await self._redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error("cache_get_error", key=key, error=str(e))
            return None

    async def set(
        self, key: str, value: Any, ttl: Optional[int] = None
    ) -> bool:
        if not self._redis:
            return False
        try:
            ttl = ttl or settings.redis_cache_ttl
            await self._redis.setex(key, ttl, json.dumps(value, default=str))
            return True
        except Exception as e:
            logger.error("cache_set_error", key=key, error=str(e))
            return False

    async def delete(self, key: str) -> bool:
        if not self._redis:
            return False
        try:
            await self._redis.delete(key)
            return True
        except Exception:
            return False

    async def exists(self, key: str) -> bool:
        if not self._redis:
            return False
        try:
            return await self._redis.exists(key) > 0
        except Exception:
            return False

    async def close(self) -> None:
        if self._redis:
            await self._redis.aclose()
            self._redis = None
