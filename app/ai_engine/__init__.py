"""AI interpretation layer for the Vedic Kundali engine.

This package is additive: it never re-implements astrology calculations.
It orchestrates existing services, normalizes their responses, and
proxies them to an LLM provider for natural-language interpretation.

Phase 1 scope: configuration, exceptions, and the context builder.
"""

from app.ai_engine.config import AISettings, get_ai_settings
from app.ai_engine.exceptions import (
    AIEngineError,
    AstrologyServiceError,
    InvalidLLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
    MissingChartDataError,
    RetrievalError,
    UnauthorizedProfileError,
    VectorStoreUnavailableError,
)

__all__ = [
    "AISettings",
    "get_ai_settings",
    "AIEngineError",
    "AstrologyServiceError",
    "InvalidLLMResponseError",
    "LLMTimeoutError",
    "LLMUnavailableError",
    "MissingChartDataError",
    "RetrievalError",
    "UnauthorizedProfileError",
    "VectorStoreUnavailableError",
]