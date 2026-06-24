from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    UserResponse,
)
from app.core.dependencies import get_db_session, get_current_user
from app.core.security import decode_token
from app.db.repositories.base import BaseRepository
from app.db.models.user import User
from app.services.auth import AuthService
from app.telemetry.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_db_session),
):
    repo = BaseRepository(db, User)
    service = AuthService(repo)
    try:
        user = await service.register(body.email, body.password, body.full_name)
        access_token, refresh_token, _ = await service.login(body.email, body.password)
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: AsyncSession = Depends(get_db_session),
):
    repo = BaseRepository(db, User)
    service = AuthService(repo)
    try:
        access_token, refresh_token, user = await service.login(body.email, body.password)
        logger.info("user_logged_in", user_id=str(user.id))
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest):
    payload = decode_token(body.refresh_token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    from app.core.security import create_access_token, create_refresh_token
    new_access = create_access_token(payload.sub, payload.role)
    new_refresh = create_refresh_token(payload.sub, payload.role)
    return TokenResponse(access_token=new_access, refresh_token=new_refresh)


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    repo = BaseRepository(db, User)
    from uuid import UUID
    user = await repo.get(UUID(current_user.sub))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
    )
