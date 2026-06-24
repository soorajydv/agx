from prometheus_client import Counter, Histogram, Gauge
from prometheus_client import generate_latest, REGISTRY

api_requests_total = Counter(
    "api_requests_total",
    "Total API requests",
    ["method", "endpoint", "status"],
)

api_request_duration_seconds = Histogram(
    "api_request_duration_seconds",
    "API request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

llm_inference_duration_seconds = Histogram(
    "llm_inference_duration_seconds",
    "LLM inference duration in seconds",
    ["model", "agent_type"],
    buckets=(0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0),
)

llm_tokens_total = Counter(
    "llm_tokens_total",
    "Total LLM tokens used",
    ["model", "token_type"],
)

active_websocket_connections = Gauge(
    "active_websocket_connections",
    "Number of active WebSocket connections",
    ["agent_type"],
)

agent_requests_total = Counter(
    "agent_requests_total",
    "Total AI agent requests",
    ["agent_type", "status"],
)

db_query_duration_seconds = Histogram(
    "db_query_duration_seconds",
    "Database query duration in seconds",
    ["query_type"],
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
)

cache_hits_total = Counter(
    "cache_hits_total",
    "Total cache hits",
    ["cache_type"],
)

cache_misses_total = Counter(
    "cache_misses_total",
    "Total cache misses",
    ["cache_type"],
)

vector_search_duration_seconds = Histogram(
    "vector_search_duration_seconds",
    "Qdrant vector search duration in seconds",
    ["search_type"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)

vector_indexed_total = Gauge(
    "vector_indexed_total",
    "Total number of vectors indexed in Qdrant",
    ["collection"],
)


def get_metrics() -> bytes:
    return generate_latest(REGISTRY)
