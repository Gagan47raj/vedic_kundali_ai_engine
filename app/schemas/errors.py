"""Error response schemas."""

from pydantic import BaseModel, ConfigDict


class ErrorDetail(BaseModel):
    """Error detail inside the error envelope."""
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    request_id: str | None = None


class ErrorResponse(BaseModel):
    """Standard error response for all endpoints."""
    model_config = ConfigDict(extra="forbid")

    error: ErrorDetail

ERROR_RESPONSES = {
    401: {
        "description": "Authentication required or invalid token",
        "model": ErrorResponse,
    },
    404: {
        "description": "Resource not found",
        "model": ErrorResponse,
    },
    422: {
        "description": "Validation error",
        "model": ErrorResponse,
    },
    500: {
        "description": "Internal server error",
        "model": ErrorResponse,
    },
}