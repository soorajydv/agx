from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.db.models.listing import Listing
from app.db.repositories.base import BaseRepository


class ListingRepository(BaseRepository[Listing]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Listing)

    async def get_with_relations(self, id: UUID) -> Optional[Listing]:
        stmt = (
            select(Listing)
            .options(joinedload(Listing.vehicle), joinedload(Listing.user))
            .where(Listing.id == id)
        )
        result = await self._session.execute(stmt)
        return result.unique().scalar_one_or_none()

    async def find_by_user(
        self,
        user_id: UUID,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Listing], int]:
        conditions = [Listing.user_id == user_id]
        if status:
            conditions.append(Listing.status == status)

        count_stmt = select(func.count()).select_from(Listing).where(and_(*conditions))
        count_result = await self._session.execute(count_stmt)
        total = count_result.scalar() or 0

        stmt = (
            select(Listing)
            .options(joinedload(Listing.vehicle))
            .where(and_(*conditions))
            .order_by(Listing.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        listings = list(result.unique().scalars().all())
        return listings, total
