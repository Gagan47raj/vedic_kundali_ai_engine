"""Application exception types and global handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class for all application-level errors.

    Subclasses should set ``status_code`` and ``code``.
    """

    status_code: int = 500
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)

class NotFoundError(AppError):
    """Resource not found."""
    status_code = 404
    code = "NOT_FOUND"


class ValidationError(AppError):
    """Invalid request data."""
    status_code = 422
    code = "VALIDATION_ERROR"


class AuthenticationError(AppError):
    """Authentication failed or missing."""
    status_code = 401
    code = "AUTHENTICATION_ERROR"


class AuthorizationError(AppError):
    """Authenticated but not authorized."""
    status_code = 403
    code = "AUTHORIZATION_ERROR"


class ConflictError(AppError):
    """Resource already exists."""
    status_code = 409
    code = "CONFLICT"
    
def _error_body(code: str, message: str, request_id: str | None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "request_id": request_id,
        }
    }


def _get_request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def register_exception_handlers(app: FastAPI) -> None:
    """Register handlers for all exception categories.

    Called once from ``main.py`` after the app is created.
    """

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        logger.warning(
            "application error",
            extra={"code": exc.code, "path": request.url.path},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(exc.code, exc.message, _get_request_id(request)),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Collapse Pydantic's nested error list into a readable message.
        messages = []
        for err in exc.errors():
            loc = " → ".join(str(part) for part in err["loc"])
            messages.append(f"{loc}: {err['msg']}")
        message = "; ".join(messages) if messages else "Invalid request."
        logger.info(
            "validation error",
            extra={"path": request.url.path, "errors": exc.errors()},
        )
        return JSONResponse(
            status_code=422,
            content=_error_body("VALIDATION_ERROR", message, _get_request_id(request)),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        logger.info(
            "http exception",
            extra={"status_code": exc.status_code, "path": request.url.path},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(
                f"HTTP_{exc.status_code}", str(exc.detail), _get_request_id(request)
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled exception",
            extra={"path": request.url.path, "exception_type": type(exc).__name__},
        )
        # Never leak internal details to the client.
        return JSONResponse(
            status_code=500,
            content=_error_body(
                "INTERNAL_ERROR",
                "An unexpected error occurred. Please try again later.",
                _get_request_id(request),
            ),
        )

class BirthTimeError(AppError):
    """Base class for birth-time validation failures."""

    status_code = 422
    code = "BIRTH_TIME_ERROR"


class AmbiguousTimeError(BirthTimeError):
    """Local birth time occurs twice due to DST fall-back."""

    code = "AMBIGUOUS_BIRTH_TIME"


class NonExistentTimeError(BirthTimeError):
    """Local birth time does not exist due to DST spring-forward gap."""

    code = "NONEXISTENT_BIRTH_TIME"
