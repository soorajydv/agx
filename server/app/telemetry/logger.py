import structlog
from structlog.processors import JSONRenderer, TimeStamper, format_exc_info
from structlog.typing import EventDict
from typing import Any

from app.core.config import settings


def add_request_id(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    request_id = event_dict.pop("request_id", None) or event_dict.pop(
        "_request_id", None
    )
    if request_id:
        event_dict["request_id"] = request_id
    return event_dict


def add_user_info(logger: Any, method_name: str, event_dict: EventDict) -> EventDict:
    user_id = event_dict.pop("user_id", None)
    if user_id:
        event_dict["user_id"] = str(user_id)
    return event_dict


def setup_logging() -> None:
    shared_processors: list[Any] = [
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        TimeStamper(fmt="iso", utc=True),
        add_request_id,
        add_user_info,
        structlog.processors.StackInfoRenderer(),
        format_exc_info,
    ]

    if settings.log_json:
        shared_processors.append(JSONRenderer())
    else:
        shared_processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name or __name__)
