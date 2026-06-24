from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status, WebSocket
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token, TokenPayload
from app.db.session import get_db
from app.db.repositories.conversation_repo import ConversationRepository
from app.db.repositories.vehicle_repo import VehicleRepository
from app.db.repositories.listing_repo import ListingRepository
from app.services.cache import CacheService
from app.services.llm.client import LLMClient
from app.telemetry.logger import get_logger

security_scheme = HTTPBearer(auto_error=False)
logger = get_logger(__name__)


async def get_current_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security_scheme)],
) -> TokenPayload:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    payload = decode_token(credentials.credentials)
    if payload is None or payload.exp is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return payload


async def get_optional_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(security_scheme)],
) -> Optional[TokenPayload]:
    if credentials is None:
        return None
    return decode_token(credentials.credentials)


async def get_db_session() -> AsyncSession:
    async for session in get_db():
        yield session


async def get_vehicle_repo(
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> VehicleRepository:
    return VehicleRepository(db)


async def get_listing_repo(
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ListingRepository:
    return ListingRepository(db)


async def get_conversation_repo(
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> ConversationRepository:
    return ConversationRepository(db)


async def get_cache_service() -> CacheService:
    return CacheService()


async def get_llm_client() -> LLMClient:
    return LLMClient()


async def websocket_auth(websocket: WebSocket) -> Optional[TokenPayload]:
    token = websocket.query_params.get("token")
    if token:
        payload = decode_token(token)
        if payload:
            return payload
    return None
