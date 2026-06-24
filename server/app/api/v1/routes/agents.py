from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.agent import (
    BuyAgentRequest,
    BuyAgentResponse,
    SellAgentRequest,
    SellAgentResponse,
    AgentRankingRequest,
    AgentRankingResponse,
)
from app.core.dependencies import get_optional_user
from app.core.security import TokenPayload
from app.agents.orchestrator import AgentOrchestrator

router = APIRouter()


@router.post("/buy", response_model=BuyAgentResponse)
async def buy_agent(
    body: BuyAgentRequest,
    current_user: TokenPayload | None = Depends(get_optional_user),
):
    orchestrator = AgentOrchestrator()
    result = await orchestrator.process(
        agent_type="buy",
        session_id=body.session_id,
        message=body.message,
        user_id=current_user.sub if current_user else None,
    )
    return BuyAgentResponse(**result)


@router.post("/sell", response_model=SellAgentResponse)
async def sell_agent(
    body: SellAgentRequest,
    current_user: TokenPayload | None = Depends(get_optional_user),
):
    orchestrator = AgentOrchestrator()
    result = await orchestrator.process(
        agent_type="sell",
        session_id=body.session_id,
        message=body.message,
        user_id=current_user.sub if current_user else None,
    )
    return SellAgentResponse(**result)


@router.post("/buy/ranking", response_model=AgentRankingResponse)
async def rank_vehicles(body: AgentRankingRequest):
    from app.agents.buy_agent.tools import BuyAgentTools
    from app.agents.buy_agent.schemas import UserPreferences

    tools = BuyAgentTools()
    prefs = UserPreferences(**body.preferences)
    from uuid import UUID
    from app.db.repositories.vehicle_repo import VehicleRepository
    from app.db.session import async_session_factory

    async with async_session_factory() as session:
        repo = VehicleRepository(session)
        vehicles = []
        for vid in body.vehicle_ids:
            v = await repo.get(UUID(vid))
            if v:
                vehicles.append({
                    "id": str(v.id),
                    "make": v.make,
                    "model": v.model,
                    "year": v.year,
                    "fuel_type": v.fuel_type,
                    "mileage": v.mileage,
                    "price": v.price,
                    "currency": v.currency,
                    "location": v.location,
                })

    rankings = tools.rank_vehicles(vehicles, prefs)
    return AgentRankingResponse(
        rankings=[r.model_dump() for r in rankings],
        reasoning="Ranked by budget match, fuel type preference, mileage, and location proximity",
    )
