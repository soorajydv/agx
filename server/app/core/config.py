from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, PostgresDsn, RedisDsn, SecretStr, field_validator
from typing import Optional

_SERVER_DIR = Path(__file__).resolve().parents[2]

# Repo-root .env first, then server/.env (later files override earlier ones).
# Missing files are ignored, so this also works inside the Docker image.
_ENV_FILES = (_SERVER_DIR.parent / ".env", _SERVER_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AI Vehicle Marketplace"
    debug: bool = False
    environment: str = "development"

    server_host: str = "0.0.0.0"
    server_port: int = 8000
    # Accepts a JSON list or a plain comma-separated string
    # (e.g. ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000).
    allowed_origins: list[str] | str = ["http://localhost:3000"]

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _split_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    postgres_dsn: PostgresDsn = Field(
        "postgresql+asyncpg://agx:agx@localhost:5432/agx", alias="DATABASE_URL"
    )
    redis_dsn: RedisDsn = Field(
        "redis://localhost:6379/0", alias="REDIS_URL"
    )
    redis_cache_ttl: int = 300

    jwt_secret_key: str = Field("change-me-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    vllm_base_url: str = Field("http://localhost:8001/v1", alias="VLLM_BASE_URL")
    vllm_api_key: Optional[str] = Field(None, alias="VLLM_API_KEY")
    vllm_model: str = "meta-llama/Llama-3.1-8B-Instruct"
    vllm_max_tokens: int = 2048
    vllm_temperature: float = 0.7
    llm_allow_local_fallback: bool = Field(True, alias="LLM_ALLOW_LOCAL_FALLBACK")
    vllm_device: str = Field("auto", alias="VLLM_DEVICE")

    # LLM provider chain, tried in order; the built-in rule-based reply is the
    # last resort. Valid names: groq, ollama, vllm.
    llm_providers: str = Field("groq,ollama", alias="LLM_PROVIDERS")
    # After a provider fails, skip it for this long before trying it again.
    llm_failure_cooldown_seconds: int = Field(60, alias="LLM_FAILURE_COOLDOWN_SECONDS")

    groq_api_key: Optional[SecretStr] = Field(None, alias="GROQ_API_KEY")
    groq_base_url: str = Field("https://api.groq.com/openai/v1", alias="GROQ_BASE_URL")
    # One model or a comma-separated list, tried in order. Groq rate-limits
    # each model separately, so extra models add capacity on the free tier.
    groq_model: str = Field(
        "openai/gpt-oss-120b,openai/gpt-oss-20b,qwen/qwen3.8-27b", alias="GROQ_MODEL"
    )
    # Only sent to reasoning models (gpt-oss); "low" keeps replies fast.
    groq_reasoning_effort: Optional[str] = Field("low", alias="GROQ_REASONING_EFFORT")
    groq_timeout_seconds: float = Field(30, alias="GROQ_TIMEOUT_SECONDS")

    ollama_base_url: str = Field("http://localhost:11434/v1", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field("llama3.2", alias="OLLAMA_MODEL")
    ollama_timeout_seconds: float = Field(120, alias="OLLAMA_TIMEOUT_SECONDS")

    # Buy agent cost/speed controls. LLM ranking is token-heavy (~2k tokens,
    # ~90 s on a CPU-only Ollama model) and only feeds the suggestions list, so
    # the rule-based ranker is the default. The final answer receives only the
    # top-N ranked vehicles to keep its prompt short.
    llm_ranking_enabled: bool = Field(False, alias="LLM_RANKING_ENABLED")
    llm_context_vehicles: int = Field(8, alias="LLM_CONTEXT_VEHICLES")

    @property
    def groq_model_list(self) -> list[str]:
        return [m.strip() for m in self.groq_model.split(",") if m.strip()]

    @property
    def llm_provider_list(self) -> list[str]:
        return [p.strip().lower() for p in self.llm_providers.split(",") if p.strip()]

    sentry_dsn: Optional[str] = Field(None, alias="SENTRY_DSN")
    log_level: str = "INFO"
    log_json: bool = True

    celery_broker_url: str = Field("redis://localhost:6379/1", alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field("redis://localhost:6379/2", alias="CELERY_RESULT_BACKEND")

    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_window: int = 60

    qdrant_host: str = Field("localhost", alias="QDRANT_HOST")
    qdrant_port: int = Field(6333, alias="QDRANT_PORT")
    qdrant_collection: str = "vehicles"
    qdrant_vector_size: int = 384
    embedding_model: str = Field(
        "sentence-transformers/all-MiniLM-L6-v2", alias="EMBEDDING_MODEL"
    )


settings = Settings()
