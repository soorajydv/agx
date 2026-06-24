from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, PostgresDsn, RedisDsn
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AI Vehicle Marketplace"
    debug: bool = False
    environment: str = "development"

    server_host: str = "0.0.0.0"
    server_port: int = 8000
    allowed_origins: list[str] = ["http://localhost:3000"]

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
