from typing import Optional

from app.db.repositories.base import BaseRepository
from app.db.models.user import User
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token


class AuthService:
    def __init__(self, user_repo: BaseRepository[User]):
        self._repo = user_repo

    async def register(self, email: str, password: str, full_name: str) -> User:
        existing = await self._repo.find_one(email=email)
        if existing:
            raise ValueError("Email already registered")
        return await self._repo.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
        )

    async def login(self, email: str, password: str) -> tuple[str, str, User]:
        user = await self._repo.find_one(email=email)
        if not user or not verify_password(password, user.hashed_password):
            raise ValueError("Invalid email or password")
        if not user.is_active:
            raise ValueError("Account is disabled")
        access_token = create_access_token(str(user.id), user.role)
        refresh_token = create_refresh_token(str(user.id), user.role)
        return access_token, refresh_token, user

    async def get_user(self, user_id: str) -> Optional[User]:
        from uuid import UUID
        return await self._repo.get(UUID(user_id))
