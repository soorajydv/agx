from __future__ import annotations

import json
import re
from typing import Any, AsyncGenerator, Awaitable, Callable, Literal
import time

from langgraph.graph import START, END
from langgraph.graph.state import StateGraph, CompiledStateGraph
from langgraph.checkpoint.memory import MemorySaver
from typing_extensions import TypedDict

from app.agents.buy_agent.prompts import (
    BUY_AGENT_SYSTEM_PROMPT,
    BUY_AGENT_EXTRACTION_PROMPT,
    BUY_AGENT_REWRITE_PROMPT,
    BUY_AGENT_RANKING_PROMPT,
    build_context_block,
)
from app.agents.buy_agent.schemas import UserPreferences, RankedVehicle
from app.agents.buy_agent.tools import BuyAgentTools
from app.core.config import settings
from app.core.money import parse_budget
from app.db.repositories.vehicle_repo import VehicleRepository
from app.db.session import async_session_factory
from app.services.llm.langchain_client import LangChainLLMClient
from app.services.vector_store import vector_store
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


_INVENTORY_PATTERNS = re.compile(
    r"(how many|count|total|list of|what.*make|what.*model|available|inventory|tell me about|what do you have)",
    re.IGNORECASE,
)


class AgentState(TypedDict):
    session_id: str
    user_id: str | None
    message: str
    rewritten_query: str
    preferences: dict[str, Any]
    search_results: list[dict]
    rankings: list[dict]
    conversation_history: list[dict]
    reply: str
    needs_clarification: bool
    done: bool
    _inventory_context: dict | None


def _make_initial_state(
    session_id: str, message: str, user_id: str | None
) -> AgentState:
    return {
        "session_id": session_id,
        "user_id": user_id,
        "message": message,
        "rewritten_query": message,
        "preferences": {},
        "search_results": [],
        "rankings": [],
        "conversation_history": [],
        "reply": "",
        "needs_clarification": False,
        "done": False,
        "_inventory_context": None,
    }


def _top_ranked(vehicles: list[dict], rankings: list[dict], limit: int) -> list[dict]:
    """Order vehicles by their ranking score (best first) and keep the top `limit`.
    Ranking ids may be full UUIDs or 8-char prefixes (LLM ranking)."""
    if not rankings:
        return vehicles[:limit]
    score: dict[str, float] = {}
    for r in rankings:
        rid = str(r.get("vehicle_id", ""))
        for v in vehicles:
            if v["id"] == rid or (len(rid) >= 8 and v["id"].startswith(rid)):
                score.setdefault(v["id"], float(r.get("score", 0)))
    ordered = sorted(vehicles, key=lambda v: score.get(v["id"], float("-inf")), reverse=True)
    return ordered[:limit]


def _json_from_llm(text: str) -> dict | None:
    try:
        start = text.index("{")
        end = text.rindex("}") + 1
        return json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        return None


def _json_array_from_llm(text: str) -> list[dict] | None:
    try:
        start = text.index("[")
        end = text.rindex("]") + 1
        return json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        return None


class BuyAgentGraph:
    def __init__(self, llm_client: LangChainLLMClient | None = None) -> None:
        self._llm = llm_client or LangChainLLMClient()
        self._tools = BuyAgentTools()
        self._sessions: dict[str, dict] = {}
        self._stream_callbacks: dict[str, Callable[[str], Awaitable[None]]] = {}
        self._graph = self._build_graph()

    def _build_graph(self) -> CompiledStateGraph:
        builder = StateGraph(AgentState)

        builder.add_node("rewrite_query", self._rewrite_query)
        builder.add_node("extract_preferences", self._extract_preferences)
        builder.add_node("search_vehicles", self._search_vehicles)
        builder.add_node("rank_vehicles", self._rank_vehicles)
        builder.add_node("generate_response", self._generate_response)

        builder.add_edge("rewrite_query", "extract_preferences")
        builder.add_conditional_edges(
            "extract_preferences",
            self._route_after_extraction,
            {"search": "search_vehicles", "clarify": "search_vehicles"},
        )
        builder.add_edge("search_vehicles", "rank_vehicles")
        builder.add_conditional_edges(
            "rank_vehicles",
            self._route_after_ranking,
            {"respond": "generate_response", "clarify": "generate_response"},
        )
        builder.add_edge("generate_response", END)

        builder.set_entry_point("rewrite_query")

        return builder.compile(checkpointer=MemorySaver())

    async def _rewrite_query(self, state: AgentState) -> dict:
        msg = state["message"].strip()
        if not msg:
            return {"rewritten_query": msg}
        if len(msg.split()) <= 2 and _INVENTORY_PATTERNS.search(msg):
            return {"rewritten_query": msg}

        rewrite_msgs = [
            {"role": "system", "content": BUY_AGENT_REWRITE_PROMPT},
            {"role": "user", "content": msg},
        ]
        try:
            result = await self._llm.chat_completion(rewrite_msgs, max_tokens=200)
            parsed = _json_from_llm(result["choices"][0]["message"]["content"])
            if parsed and "rewritten" in parsed:
                return {"rewritten_query": parsed["rewritten"]}
        except Exception as e:
            logger.warning("query_rewrite_failed", error=str(e))

        return {"rewritten_query": msg}

    async def _extract_preferences(self, state: AgentState) -> dict:
        previous = UserPreferences(**state.get("preferences", {}))

        extracted = await self._llm_extract(state["message"])

        if not extracted:
            if not self._llm.is_available:
                keyword_prefs = self._tools.keyword_extract(state["message"])
                merged = UserPreferences(**previous.model_dump(exclude_none=True))
                for field in merged.model_fields:
                    val = getattr(keyword_prefs, field)
                    if val is not None:
                        setattr(merged, field, val)
                return {"preferences": self._apply_explicit_budget(merged, state["message"])}
            return {"preferences": self._apply_explicit_budget(previous, state["message"])}

        current = UserPreferences(**extracted)

        merged = UserPreferences(**previous.model_dump(exclude_none=True))
        for field in merged.model_fields:
            new_val = getattr(current, field)
            if new_val is not None:
                setattr(merged, field, new_val)

        return {"preferences": self._apply_explicit_budget(merged, state["message"])}

    @staticmethod
    def _apply_explicit_budget(prefs: UserPreferences, message: str) -> dict:
        """An explicit amount in the message ("under 30 lakh") overrides the
        LLM's budget - small local models often get lakh/crore math wrong."""
        budget = parse_budget(message)
        if budget:
            lo, hi = budget
            if lo is not None:
                prefs.budget_min = lo
            if hi is not None:
                prefs.budget_max = hi
        return prefs.model_dump(exclude_none=True)

    async def _llm_extract(self, message: str) -> dict | None:
        try:
            msgs = [
                {"role": "system", "content": BUY_AGENT_EXTRACTION_PROMPT},
                {"role": "user", "content": message},
            ]
            result = await self._llm.chat_completion(msgs, max_tokens=300)
            parsed = _json_from_llm(result["choices"][0]["message"]["content"])
            if parsed:
                parsed.pop("intent", None)
            return parsed
        except Exception as e:
            logger.warning("llm_extraction_failed", error=str(e))
            return None

    def _route_after_extraction(
        self, state: AgentState
    ) -> Literal["search", "clarify"]:
        prefs = UserPreferences(**state["preferences"])
        has_prefs = any(
            [
                prefs.budget_max,
                prefs.budget_min,
                prefs.fuel_type,
                prefs.make,
                prefs.location,
                prefs.max_mileage,
                prefs.body_type,
                prefs.transmission,
            ]
        )
        return "search" if has_prefs else "clarify"

    async def _search_vehicles(self, state: AgentState) -> dict:
        prefs = UserPreferences(**state["preferences"])
        msg = state["message"]
        is_general_query = not any(
            [
                prefs.budget_max,
                prefs.budget_min,
                prefs.make,
                prefs.fuel_type,
                prefs.location,
                prefs.max_mileage,
            ]
        )

        if is_general_query and _INVENTORY_PATTERNS.search(msg):
            summary = await self._get_inventory_summary()
            return {
                "_inventory_context": summary,
                "search_results": summary.get("sample_vehicles", []),
            }

        vehicles = await self._tools.search_vehicles(prefs)

        requested_make = prefs.make
        no_exact_matches = requested_make and not any(
            v.get("make", "").lower() == requested_make.lower() for v in vehicles
        )

        if no_exact_matches:
            fallback_prefs = prefs.model_copy(update={"make": None, "model": None})
            fallback = await self._tools.search_vehicles(fallback_prefs)
            seen_ids = {v["id"] for v in vehicles}
            for v in fallback:
                if v["id"] not in seen_ids:
                    v["_alt_for"] = requested_make
                    vehicles.append(v)

        if vector_store:
            try:
                search_text = state.get("rewritten_query", state["message"])
                if no_exact_matches:
                    search_text = f"vehicles similar to {requested_make} or alternatives within budget, fuel type: {prefs.fuel_type or 'any'}"
                semantic = await vector_store.search_by_text(search_text, limit=15)
                seen_ids = {v["id"] for v in vehicles}
                for r in semantic:
                    if r.get("id") not in seen_ids and r.get("make"):
                        if no_exact_matches:
                            r["_alt_for"] = requested_make
                        vehicles.append(r)
            except Exception as e:
                logger.warning("vector_search_failed", error=str(e))

        return {"search_results": vehicles}

    async def _get_inventory_summary(self) -> dict:
        async with async_session_factory() as session:
            repo = VehicleRepository(session)
            vehicles, total = await repo.search(limit=100)
            makes: dict[str, int] = {}
            models: dict[str, list[str]] = {}
            fuel_types: set[str] = set()
            for v in vehicles:
                makes[v.make] = makes.get(v.make, 0) + 1
                models.setdefault(v.make, []).append(v.model)
                fuel_types.add(v.fuel_type)
            sample = [
                {
                    "id": str(v.id),
                    "make": v.make,
                    "model": v.model,
                    "year": v.year,
                    "fuel_type": v.fuel_type,
                    "body_type": v.body_type,
                    "transmission": v.transmission,
                    "mileage": v.mileage,
                    "price": v.price,
                    "currency": v.currency,
                    "location": v.location,
                }
                for v in vehicles[:5]
            ]
            return {
                "total_vehicles": total,
                "total_makes": len(makes),
                "makes": dict(sorted(makes.items(), key=lambda x: -x[1])),
                "models_by_make": {m: sorted(set(ms)) for m, ms in models.items()},
                "fuel_types": sorted(fuel_types),
                "body_types": list(set(v.body_type for v in vehicles if v.body_type)),
                "sample_vehicles": sample,
            }

    async def _rank_vehicles(self, state: AgentState) -> dict:
        prefs = UserPreferences(**state["preferences"])
        vehicles = state["search_results"]
        if not vehicles:
            return {"rankings": []}

        if settings.llm_ranking_enabled:
            llm_rankings = await self._llm_rank(vehicles, prefs)
            if llm_rankings:
                return {"rankings": [r.model_dump() for r in llm_rankings]}

        rankings = self._tools.rank_vehicles(vehicles, prefs)
        return {"rankings": [r.model_dump() for r in rankings]}

    async def _llm_rank(
        self, vehicles: list[dict], prefs: UserPreferences
    ) -> list[RankedVehicle] | None:
        try:
            vehicles_text = "\n".join(
                f"- ID={v['id'][:8]} | {v['year']} {v['make']} {v['model']} | "
                f"{v['fuel_type']} | {v.get('body_type') or 'N/A'} | "
                f"{v.get('transmission') or 'N/A'} | {v['mileage']:,} km | "
                f"${v['price']:,.0f} | {v['location']}"
                for v in vehicles[:20]
            )
            msgs = [
                {"role": "system", "content": BUY_AGENT_RANKING_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"User preferences: {prefs.model_dump(exclude_none=True)}\n\n"
                        f"Vehicles to rank:\n{vehicles_text}\n\n"
                        "Return a JSON array of {vehicle_id, score, reasoning} objects."
                    ),
                },
            ]
            result = await self._llm.chat_completion(msgs, max_tokens=500)
            parsed = _json_array_from_llm(result["choices"][0]["message"]["content"])
            if parsed:
                valid = []
                for r in parsed:
                    if "vehicle_id" in r and "score" in r:
                        valid.append(
                            RankedVehicle(
                                vehicle_id=r["vehicle_id"],
                                score=min(100, max(0, float(r["score"]))),
                                reasoning=r.get("reasoning", ""),
                                match_factors=r.get("match_factors", []),
                            )
                        )
                return valid
        except Exception as e:
            logger.warning("llm_ranking_failed", error=str(e))
        return None

    def _route_after_ranking(
        self, state: AgentState
    ) -> Literal["respond", "clarify"]:
        if state["rankings"]:
            return "respond"
        prefs = UserPreferences(**state["preferences"])
        has_any = any(
            [
                prefs.budget_min,
                prefs.budget_max,
                prefs.fuel_type,
                prefs.make,
                prefs.location,
                prefs.max_mileage,
                prefs.body_type,
                prefs.transmission,
            ]
        )
        return "respond" if has_any else "clarify"

    async def _generate_response(self, state: AgentState) -> dict:
        prefs = UserPreferences(**state["preferences"])
        vehicles = _top_ranked(state["search_results"], state["rankings"], settings.llm_context_vehicles)
        context = build_context_block(
            vehicles,
            inventory_context=state.get("_inventory_context"),
            prefs_dict=prefs.model_dump(exclude_none=True) or None,
        )

        history = state.get("conversation_history", [])[-6:]
        user_query = state["message"]
        user_content = f"USER QUERY: {user_query}"

        messages = [
            {"role": "system", "content": BUY_AGENT_SYSTEM_PROMPT},
            {"role": "system", "content": context},
            *history,
            {"role": "user", "content": user_content},
        ]

        stream_callback = self._stream_callbacks.get(state["session_id"])
        if stream_callback:
            chunks: list[str] = []
            async for chunk in self._llm.chat_completion_stream(messages):
                chunks.append(chunk)
                await stream_callback(chunk)
            reply = "".join(chunks)
        else:
            result = await self._llm.chat_completion(messages)
            reply = result["choices"][0]["message"]["content"]

        agent_requests_total = __import__(
            "app.telemetry.metrics", fromlist=["agent_requests_total"]
        ).agent_requests_total
        agent_requests_total.labels(agent_type="buy", status="success").inc()

        new_history = list(history)
        new_history.append({"role": "user", "content": user_query})
        new_history.append({"role": "assistant", "content": reply})

        logger.info(
            "buy_agent_response",
            session_id=state["session_id"],
            vehicle_count=len(vehicles),
            preferences=prefs.model_dump(exclude_none=True),
        )

        return {
            "reply": reply,
            "conversation_history": new_history,
            "done": True,
        }

    async def process_with_stream(
        self,
        session_id: str,
        message: str,
        on_chunk: Callable[[str], Awaitable[None]],
        user_id: str | None = None,
    ) -> dict[str, Any]:
        """Run the workflow while forwarding final-answer tokens to a caller."""
        self._stream_callbacks[session_id] = on_chunk
        try:
            return await self.process(session_id, message, user_id)
        finally:
            self._stream_callbacks.pop(session_id, None)

    async def process(
        self,
        session_id: str,
        message: str,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        session = self._get_or_create_session(session_id, user_id)
        initial = _make_initial_state(session_id, message, user_id)
        initial["preferences"] = session.get("preferences", {})
        initial["conversation_history"] = session.get("conversation_history", [])

        config = {"configurable": {"thread_id": session_id}}
        result = await self._graph.ainvoke(initial, config=config)

        if result.get("preferences"):
            session["preferences"] = result["preferences"]
        if result.get("conversation_history"):
            session["conversation_history"] = result["conversation_history"]

        suggestions = [
            {
                "id": r["vehicle_id"],
                "score": r["score"],
                "reasoning": r["reasoning"],
            }
            for r in result.get("rankings", [])[:5]
        ]

        return {
            "session_id": session_id,
            "reply": result.get("reply", ""),
            "suggestions": suggestions,
            "reasoning": "Ranked by budget, fuel type, mileage, location, and brand preference",
            "llm_available": self._llm.is_available,
        }

    async def process_stream(
        self,
        session_id: str,
        message: str,
        user_id: str | None = None,
    ) -> AsyncGenerator[str, None]:
        process_result = await self.process(session_id, message, user_id)
        yield process_result.get("reply", "")

    def _get_or_create_session(self, session_id: str, user_id: str | None) -> dict:
        if session_id not in self._sessions:
            self._sessions[session_id] = {
                "preferences": {},
                "conversation_history": [],
                "user_id": user_id,
            }
        return self._sessions[session_id]
