import time
from typing import Any

from app.tasks.celery_app import celery_app
from app.agents.orchestrator import AgentOrchestrator
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_agent_task(
    self,
    agent_type: str,
    session_id: str,
    message: str,
    user_id: str | None = None,
) -> dict[str, Any]:
    import asyncio
    start = time.monotonic()
    try:
        orchestrator = AgentOrchestrator()
        result = asyncio.run(
            orchestrator.process(
                agent_type=agent_type,
                session_id=session_id,
                message=message,
                user_id=user_id,
            )
        )
        elapsed = (time.monotonic() - start) * 1000
        logger.info(
            "agent_task_completed",
            agent_type=agent_type,
            session_id=session_id,
            latency_ms=round(elapsed, 2),
        )
        return result
    except Exception as e:
        logger.error(
            "agent_task_failed",
            agent_type=agent_type,
            session_id=session_id,
            error=str(e),
        )
        raise self.retry(exc=e)


@celery_app.task
def log_agent_interaction(
    agent_type: str,
    session_id: str,
    action: str,
    input_data: dict,
    output_data: dict,
    latency_ms: int,
    prompt_tokens: int,
    response_tokens: int,
    model: str | None = None,
) -> None:
    logger.info(
        "agent_interaction_logged",
        agent_type=agent_type,
        session_id=session_id,
        action=action,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        response_tokens=response_tokens,
    )


@celery_app.task
def enrich_listing_data(listing_id: str) -> dict[str, Any]:
    from app.db.repositories.listing_repo import ListingRepository
    from app.db.session import async_session_factory
    import asyncio

    async def _enrich():
        async with async_session_factory() as session:
            repo = ListingRepository(session)
            listing = await repo.get_with_relations(listing_id)
            return {
                "status": "completed",
                "listing_id": listing_id,
            }

    return asyncio.run(_enrich())
