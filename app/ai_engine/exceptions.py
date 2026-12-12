"""AI engine exception hierarchy.

All AI exceptions subclass AppError, so the existing handlers in
app.core.exceptions.format them with the project-standard envelope:

    {"error": {"code": ..., "message": ..., "request_id": ...}}

No changes to main.py or core/exceptions.py are required.
"""

from __future__ import annotations

from app.core.exceptions import AppError


class AIEngineError(AppError):
    """Base class for all AI engine failures."""

    status_code = 500
    code = "AI_ENGINE_ERROR"


class LLMUnavailableError(AIEngineError):
    """The configured LLM provider cannot be reached."""

    status_code = 503
    code = "LLM_UNAVAILABLE"


class LLMTimeoutError(AIEngineError):
    """The LLM provider did not respond within the configured timeout."""

    status_code = 504
    code = "LLM_TIMEOUT"


class InvalidLLMResponseError(AIEngineError):
    """The LLM returned malformed or unusable output."""

    status_code = 502
    code = "INVALID_LLM_RESPONSE"


class AstrologyServiceError(AIEngineError):
    """An underlying deterministic astrology service raised or returned invalid data."""

    status_code = 500
    code = "ASTROLOGY_SERVICE_ERROR"


class MissingChartDataError(AIEngineError):
    """The chart data required to answer the question is not available."""

    status_code = 422
    code = "MISSING_CHART_DATA"


class UnauthorizedProfileError(AIEngineError):
    """The profile does not belong to the authenticated user, or was not found."""

    status_code = 404
    code = "UNAUTHORIZED_PROFILE"


class RetrievalError(AIEngineError):
    """The RAG retrieval subsystem failed."""

    status_code = 500
    code = "RETRIEVAL_ERROR"


class VectorStoreUnavailableError(AIEngineError):
    """The vector database is unreachable or not initialized."""

    status_code = 503
    code = "VECTOR_STORE_UNAVAILABLE"