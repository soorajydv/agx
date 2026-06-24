from typing import Any, Generic, Optional, TypeVar
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, session: AsyncSession, model: type[ModelType]):
        self._session = session
        self._model = model

    async def create(self, **kwargs: Any) -> ModelType:
        instance = self._model(**kwargs)
        self._session.add(instance)
        await self._session.flush()
        return instance

    async def get(self, id: UUID) -> Optional[ModelType]:
        return await self._session.get(self._model, id)

    async def find_one(self, **filters: Any) -> Optional[ModelType]:
        stmt = select(self._model).filter_by(**filters)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def find_all(self, **filters: Any) -> list[ModelType]:
        stmt = select(self._model).filter_by(**filters)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update(self, id: UUID, **kwargs: Any) -> Optional[ModelType]:
        instance = await self.get(id)
        if instance:
            for key, value in kwargs.items():
                setattr(instance, key, value)
            await self._session.flush()
        return instance

    async def delete(self, id: UUID) -> bool:
        instance = await self.get(id)
        if instance:
            await self._session.delete(instance)
            await self._session.flush()
            return True
        return False
