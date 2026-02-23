import logging
import sys
import structlog
from app.core.config import settings

def setup_logging():
    """Configure structured logging for the application."""
    
    # List of processors for structlog
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    # Different formatters for Dev vs Prod
    if settings.DEBUG:
        # Development: Nice colored logs
        processors.append(structlog.dev.ConsoleRenderer())
    else:
        # Production: JSON logs
        processors.append(structlog.processors.JSONRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Redirect standard library logging to structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
    )
