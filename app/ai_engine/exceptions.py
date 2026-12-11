"""AI engine exception hierarchy.

Mirrors the shape of app.core.exceptions (error_code + http_status) so it
can be registered with the existing exception handlers unchanged. If
app.core.exceptions uses a different base class or signature, swap the
base class here; the rest of the AI engine depends only on these names.
"""

from __future__ import annotations


class AIEngineError(Exception):
    """Base class for all AI engine failures."""

    error_code: str = "ai_engine_error"
    http_status: int = 500

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class LLMUnavailableError(AIEngineError):
    """The configured LLM provider cannot be reached."""

    error_code = "llm_unavailable"
    http_status = 503


class LLMTimeoutError(AIEngineError):
    """The LLM provider did not respond within the configured timeout."""

    error_code = "llm_timeout"
    http_status = 504


class InvalidLLMResponseError(AIEngineError):
    """The LLM returned malformed or unusable output."""

    error_code = "invalid_llm_response"
    http_status = 502


class AstrologyServiceError(AIEngineError):
    """An underlying deterministic astrology service raised or returned invalid data."""

    error_code = "astrology_service_error"
    http_status = 500


class MissingChartDataError(AIEngineError):
    """The chart data required to answer the question is not available."""

    error_code = "missing_chart_data"
    http_status = 422


class UnauthorizedProfileError(AIEngineError):
    """The profile does not belong to the authenticated user, or was not found."""

    error_code = "unauthorized_profile"
    http_status = 404


class RetrievalError(AIEngineError):
    """The RAG retrieval subsystem failed."""

    error_code = "retrieval_error"
    http_status = 500


class VectorStoreUnavailableError(AIEngineError):
    """The vector database is unreachable or not initialized."""

    error_code = "vector_store_unavailable"
    http_status = 503