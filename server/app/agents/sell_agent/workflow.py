from __future__ import annotations

from typing import Any, AsyncGenerator, Literal
import time
import uuid

from langgraph.graph import START, END
from langgraph.graph.state import StateGraph, CompiledStateGraph
from typing_extensions import TypedDict

from app.agents.sell_agent.prompts import SELL_AGENT_SYSTEM_PROMPT
from app.agents.sell_agent.schemas import VehicleData, ListingQualityScore
from app.agents.sell_agent.tools import SellAgentTools
from app.services.llm.langchain_client import LangChainLLMClient
from app.services.vector_store import vector_store
from app.db.repositories.vehicle_repo import VehicleRepository
from app.db.session import async_session_factory
from app.telemetry.logger import get_logger
from app.telemetry.metrics import llm_inference_duration_seconds, agent_requests_total

logger = get_logger(__name__)


_CONFIRM_KEYWORDS = {
    "yes", "yeah", "yep", "sure", "ok", "okay", "add", "save",
    "add it", "save it", "add to db", "add to database",
    "go ahead", "do it", "create", "create it", "publish",
}


class AgentState(TypedDict):
    session_id: str
    user_id: str | None
    message: str
    vehicle_data: dict[str, Any]
    generated_title: str | None
    generated_description: str | None
    price_suggestion: float | None
    quality_score: dict | None
    conversation_history: list[dict]
    reply: str
    has_core_data: bool
    pending_save: bool
    listing_saved: bool
    listing_id: str | None
    done: bool


def _make_initial_state(
    session_id: str, message: str, user_id: str | None
) -> AgentState:
    return {
        "session_id": session_id,
        "user_id": user_id,
        "message": message,
        "vehicle_data": {},
        "generated_title": None,
        "generated_description": None,
        "price_suggestion": None,
        "quality_score": None,
        "conversation_history": [],
        "reply": "",
        "has_core_data": False,
        "pending_save": False,
        "listing_saved": False,
        "listing_id": None,
        "done": False,
    }


class SellAgentGraph:
    REQUIRED_FIELDS = ["make", "model", "year", "mileage", "price", "location"]

    def __init__(self, llm_client: LangChainLLMClient | None = None) -> None:
        self._llm = llm_client or LangChainLLMClient()
        self._tools = SellAgentTools()
        self._sessions: dict[str, dict] = {}
        self._graph = self._build_graph()

    def _build_graph(self) -> CompiledStateGraph:
        builder = StateGraph(AgentState)

        builder.add_node("extract_vehicle_data", self._extract_vehicle_data)
        builder.add_node("generate_listing", self._generate_listing)
        builder.add_node("estimate_price", self._estimate_price)
        builder.add_node("assess_quality", self._assess_quality)
        builder.add_node("generate_response", self._generate_response)
        builder.add_node("save_listing", self._save_listing)

        builder.add_conditional_edges(
            "extract_vehicle_data",
            self._route_after_extraction,
            {
                "generate_listing": "generate_listing",
                "save_listing": "save_listing",
                "clarify": "generate_response",
            },
        )
        builder.add_edge("generate_listing", "estimate_price")
        builder.add_edge("estimate_price", "assess_quality")
        builder.add_edge("assess_quality", "generate_response")
        builder.add_conditional_edges(
            "generate_response",
            self._route_after_response,
            {
                "save_listing": "save_listing",
                "end": END,
            },
        )
        builder.add_edge("save_listing", END)

        builder.set_entry_point("extract_vehicle_data")

        return builder.compile()

    def _extract_vehicle_data(self, state: AgentState) -> dict:
        extracted = self._tools.extract_vehicle_data(state["message"])
        existing = VehicleData(**state.get("vehicle_data", {}))
        merged = existing.model_copy()
        for field in merged.model_fields:
            new_val = getattr(extracted, field)
            if new_val not in (None, [], ""):
                setattr(merged, field, new_val)

        vd = merged
        has_core = all(
            getattr(vd, f, None) not in (None, "", 0) for f in self.REQUIRED_FIELDS
        )

        return {
            "vehicle_data": vd.model_dump(exclude_none=True),
            "has_core_data": has_core,
        }

    def _route_after_extraction(
        self, state: AgentState
    ) -> Literal["generate_listing", "save_listing", "clarify"]:
        if state.get("listing_saved"):
            return "clarify"
        if state.get("has_core_data"):
            if self._is_confirming_save(state.get("message", "")):
                return "save_listing"
            return "generate_listing"
        return "clarify"

    def _route_after_response(
        self, state: AgentState
    ) -> Literal["save_listing", "end"]:
        return "end"

    @staticmethod
    def _is_confirming_save(message: str) -> bool:
        cleaned = message.strip().lower().rstrip(".!?")
        return cleaned in _CONFIRM_KEYWORDS or any(
            kw in cleaned for kw in ("add", "save", "yes", "publish", "create")
        )

    def _generate_listing(self, state: AgentState) -> dict:
        vd = VehicleData(**state["vehicle_data"])
        title = self._tools.generate_title(vd)
        description = self._tools.generate_description(vd)
        return {
            "generated_title": title,
            "generated_description": description,
        }

    async def _estimate_price(self, state: AgentState) -> dict:
        vd = VehicleData(**state["vehicle_data"])
        market = await self._tools.estimate_market_price(
            vd.make or "", vd.model or "", vd.year or 2025, vd.mileage or 0
        )
        price_suggestion = market["suggested_price"] if market else None

        if vector_store and vd.make and vd.model:
            try:
                query = f"{vd.make} {vd.model} {vd.year}"
                similar = await vector_store.search_by_text(query, limit=5)
                if similar and market:
                    sim_prices = [
                        s.get("price", 0)
                        for s in similar
                        if s.get("price")
                    ]
                    if sim_prices:
                        avg_sim = sum(sim_prices) / len(sim_prices)
                        price_suggestion = round(
                            (price_suggestion + avg_sim) / 2, -3
                        )
            except Exception as e:
                logger.warning("vector_price_estimation_failed", error=str(e))

        return {"price_suggestion": price_suggestion}

    def _assess_quality(self, state: AgentState) -> dict:
        vd = VehicleData(**state["vehicle_data"])
        quality = self._tools.calculate_quality_score(vd)
        return {"quality_score": quality.model_dump()}

    async def _generate_response(self, state: AgentState) -> dict:
        vd = VehicleData(**state["vehicle_data"])
        quality = state.get("quality_score")

        if state.get("listing_saved"):
            reply = self._build_saved_confirmation(state)
            token_info = {"prompt_tokens": 0, "response_tokens": 0}
        elif not state.get("has_core_data"):
            missing = [
                f
                for f in self.REQUIRED_FIELDS
                if getattr(vd, f, None) in (None, "", 0)
            ]
            reply = (
                "I can help create a great listing for your vehicle! "
                "I still need the following details:\n"
                + "\n".join(f"- {f.replace('_', ' ').title()}" for f in missing)
                + "\n\nPlease provide these details so I can generate a polished listing."
            )
            token_info = {"prompt_tokens": 0, "response_tokens": 0}
        else:
            if self._llm.is_available:
                messages = [
                    {"role": "system", "content": SELL_AGENT_SYSTEM_PROMPT},
                    {"role": "system", "content": self._build_context(state)},
                    *state.get("conversation_history", [])[-6:],
                    {"role": "user", "content": state["message"]},
                ]
                start = time.monotonic()
                result = await self._llm.chat_completion(messages)
                reply = result["choices"][0]["message"]["content"]
                elapsed = (time.monotonic() - start) * 1000
                usage = result.get("usage", {})
                token_info = {
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "response_tokens": usage.get("completion_tokens", 0),
                }
                llm_inference_duration_seconds.labels(
                    model=self._llm.model, agent_type="sell"
                ).observe(elapsed / 1000)
            else:
                reply = self._build_sell_reply(state)
                token_info = {"prompt_tokens": 0, "response_tokens": 0}

        agent_requests_total.labels(agent_type="sell", status="success").inc()

        new_history = list(state.get("conversation_history", []))
        new_history.append({"role": "user", "content": state["message"]})
        new_history.append({"role": "assistant", "content": reply})

        missing_fields = quality.get("missing_fields", []) if quality else []

        logger.info(
            "sell_agent_response",
            session_id=state["session_id"],
            has_core_data=state.get("has_core_data", False),
            pending_save=state.get("pending_save", False),
            listing_saved=state.get("listing_saved", False),
            prompt_tokens=token_info["prompt_tokens"],
            response_tokens=token_info["response_tokens"],
        )

        return {
            "reply": reply,
            "conversation_history": new_history,
            "done": True,
        }

    async def _save_listing(self, state: AgentState) -> dict:
        vd = VehicleData(**state["vehicle_data"])
        price = vd.price or state.get("price_suggestion") or 0
        vehicle_id = str(uuid.uuid4())

        try:
            async with async_session_factory() as session:
                repo = VehicleRepository(session)
                vehicle = await repo.create(
                    id=uuid.UUID(vehicle_id),
                    make=vd.make or "",
                    model=vd.model or "",
                    year=vd.year or 2025,
                    fuel_type=vd.fuel_type or "petrol",
                    body_type=vd.body_type,
                    transmission=vd.transmission,
                    mileage=vd.mileage or 0,
                    price=float(price),
                    currency=vd.currency or "NPR",
                    location=vd.location or "",
                    description=state.get("generated_description") or "",
                    features=vd.features or [],
                    images=vd.images or [],
                    status="available",
                )
                await session.commit()
                logger.info(
                    "listing_saved",
                    vehicle_id=str(vehicle.id),
                    session_id=state["session_id"],
                )
        except Exception as e:
            logger.error("listing_save_failed", error=str(e), session_id=state["session_id"])
            return {
                "reply": "Sorry, I encountered an error while saving your listing. Please try again.",
                "listing_saved": False,
                "listing_id": None,
                "done": True,
            }

        reply = (
            "Your vehicle has been added to our database! "
            f"Listing ID: {vehicle_id}\n\n"
            f"Title: {state.get('generated_title') or f'{vd.year} {vd.make} {vd.model}'}\n"
            f"Price: NPR {price:,.0f}\n"
            f"Location: {vd.location}\n\n"
            "You can view your listing in the inventory. "
            "Would you like to create another listing?"
        )

        return {
            "reply": reply,
            "listing_saved": True,
            "listing_id": vehicle_id,
            "done": True,
        }

    def _build_saved_confirmation(self, state: AgentState) -> str:
        vd = VehicleData(**state["vehicle_data"])
        listing_id = state.get("listing_id", "")
        return (
            f"Your {vd.year} {vd.make} {vd.model} listing (ID: {listing_id}) "
            "has already been saved to our database. "
            "Would you like to create another listing?"
        )

    def _build_sell_reply(self, state: AgentState) -> str:
        vd = VehicleData(**state["vehicle_data"])
        parts = ["Your vehicle listing has been prepared!", ""]

        title = state.get("generated_title")
        if title:
            parts.append(f"Title: {title}")

        desc = state.get("generated_description")
        if desc:
            parts.append(f"\nDescription:\n{desc}")

        price = state.get("price_suggestion")
        if price:
            parts.append(f"\nSuggested Price: ${price:,.0f}")

        quality = state.get("quality_score")
        if quality:
            score = quality.get("quality_score")
            completeness = quality.get("completeness", 0)
            missing = quality.get("missing_fields", [])
            parts.append(f"\nListing Quality Score: {score}/100")
            parts.append(f"Completeness: {completeness}%")
            if missing:
                parts.append(f"Optional missing fields: {', '.join(missing)}")

        parts.append(
            "\nThis listing has been generated based on the information provided. "
            "Would you like to make any changes, or shall I add it to our database?"
        )
        return "\n".join(parts)

    def _build_context(self, state: AgentState) -> str:
        vd = VehicleData(**state["vehicle_data"])
        gathered = []
        for f in self.REQUIRED_FIELDS:
            val = getattr(vd, f, None)
            if val:
                gathered.append(f"{f}: {val}")
        if vd.color:
            gathered.append(f"color: {vd.color}")
        if vd.transmission:
            gathered.append(f"transmission: {vd.transmission}")
        if vd.condition:
            gathered.append(f"condition: {vd.condition}")
        if vd.features:
            gathered.append(f"features: {', '.join(vd.features[:8])}")

        parts = ["Gathered vehicle data:"]
        parts.extend(gathered)

        if state.get("price_suggestion"):
            parts.append(f"\nMarket price suggestion: ${state['price_suggestion']:,.0f}")
        if state.get("generated_title"):
            parts.append(f"Suggested title: {state['generated_title']}")

        return "\n".join(parts) if gathered else "No vehicle data collected yet."

    async def process(
        self,
        session_id: str,
        message: str,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        session = self._get_or_create_session(session_id, user_id)
        initial = _make_initial_state(session_id, message, user_id)
        initial["vehicle_data"] = session.get("vehicle_data", {})
        initial["conversation_history"] = session.get("conversation_history", [])
        initial["listing_saved"] = session.get("listing_saved", False)
        initial["pending_save"] = session.get("pending_save", False)

        result = await self._graph.ainvoke(initial)

        if result.get("vehicle_data"):
            session["vehicle_data"] = result["vehicle_data"]
        if result.get("conversation_history"):
            session["conversation_history"] = result["conversation_history"]
        if result.get("listing_saved"):
            session["listing_saved"] = True
            session["listing_id"] = result.get("listing_id")

        quality = result.get("quality_score")
        if isinstance(quality, dict):
            quality_score_float = quality.get("quality_score")
            missing = quality.get("missing_fields", [])
        else:
            quality_score_float = quality
            missing = []

        return {
            "session_id": session_id,
            "reply": result.get("reply", ""),
            "title_suggestion": result.get("generated_title"),
            "description_suggestion": result.get("generated_description"),
            "price_suggestion": result.get("price_suggestion"),
            "quality_score": quality_score_float,
            "missing_fields": missing,
            "listing_id": result.get("listing_id"),
        }

    async def process_stream(
        self,
        session_id: str,
        message: str,
        user_id: str | None = None,
    ) -> AsyncGenerator[str, None]:
        result = await self.process(session_id, message, user_id)
        yield result.get("reply", "")

    def _get_or_create_session(self, session_id: str, user_id: str | None) -> dict:
        if session_id not in self._sessions:
            self._sessions[session_id] = {
                "vehicle_data": {},
                "conversation_history": [],
                "user_id": user_id,
                "listing_saved": False,
                "pending_save": False,
                "listing_id": None,
            }
        return self._sessions[session_id]
