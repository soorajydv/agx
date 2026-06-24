import sentry_sdk

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.events import lifespan
from app.api.v1 import v1_router
from app.telemetry.middleware import TelemetryMiddleware
from app.telemetry.logger import setup_logging, get_logger
from app.telemetry.metrics import get_metrics
from app.telemetry.tracing import setup_tracing

if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        traces_sample_rate=0.25,
        profiles_sample_rate=0.1,
    )

setup_logging()
logger = get_logger(__name__)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="AI-Powered Vehicle Marketplace Platform",
    lifespan=lifespan,
    docs_url="/docs" if settings.environment == "development" else None,
    redoc_url="/redoc" if settings.environment == "development" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(TelemetryMiddleware)

app.include_router(v1_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "unhandled_exception",
        path=request.url.path,
        method=request.method,
        error=str(exc),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "request_id": getattr(request.state, "request_id", None)},
    )


@app.get("/health")
async def health():
    from app.services.vector_store import vector_store

    qdrant_status = "unknown"
    try:
        count = await vector_store.count()
        qdrant_status = f"connected ({count} vectors)"
    except Exception:
        qdrant_status = "unavailable"

    return {
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.environment,
        "checks": {
            "qdrant": qdrant_status,
        },
    }


@app.get("/metrics")
async def metrics():
    return get_metrics()


if settings.environment == "development":
    setup_tracing(app)
