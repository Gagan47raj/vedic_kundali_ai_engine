"""FastAPI application bootstrap."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import uuid
from app.core.access_log import AccessLogMiddleware

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from app.ai_engine.api.chat import router as ai_chat_router
from app.ai_engine.api.conversations import router as ai_conversations_router

from app.api.v1 import api_router, root_router
from app.core.config import get_settings
from app.core.database import (
    close_mongo_connection,
    connect_to_mongo,
    get_database,
)
from app.core.exceptions import register_exception_handlers
from app.core.indexes import ensure_indexes
from app.core.logging import configure_logging
from app.domain.ephemeris.adapter import configure_ephemeris_path
from app.domain.transits.cache import initialize_transit_cache


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()
    if (
        settings.environment == "production"
        and settings.jwt_secret_key == "dev-secret-change-in-production"
    ):
        raise RuntimeError(
            "JWT_SECRET_KEY must be set to a strong secret in production."
        )
    configure_ephemeris_path(settings.ephemeris_path)
    initialize_transit_cache(max_size=1000)
    await connect_to_mongo(settings)
    await ensure_indexes(get_database())
    yield
    await close_mongo_connection()


OPENAPI_TAGS = [
    {
        "name": "health",
        "description": "Health checks and service availability.",
    },
    {
        "name": "profiles",
        "description": "Create, retrieve, update, and manage Kundali profiles.",
    },
    {
        "name": "charts",
        "description": "Generate and retrieve Vedic birth charts and divisional charts.",
    },
    {
        "name": "dasha",
        "description": "Vimshottari Dasha calculations and timelines.",
    },
    {
        "name": "transits",
        "description": "Planetary transit positions and predictions.",
    },
    {
        "name": "compatibility",
        "description": "Vedic horoscope compatibility analysis.",
    },
    {
        "name": "auth",
        "description": "User registration, authentication, and JWT management.",
    },
    {
        "name": "root",
        "description": "API discovery and endpoint information.",
    },
    {
    "name": "cosmic",
    "description": "Heliocentric, geocentric, and orbital planetary data.",
},
    {
        "name": "ai",
        "description": "Conversational astrology interpretation (LLM-backed, chart-grounded).",
    },
]

app = FastAPI(
    title="Vedic Kundali API",
    version="1.0.0",
    description=(
        "Deterministic Vedic astrology calculation engine. "
        "Provides birth charts, divisional charts, dashas, transits, "
        "and compatibility analysis.\n\n"
        "## Authentication\n"
        "- JWT Bearer token (production)\n"
        "- X-User-ID header (development only)\n\n"
        "## Conventions\n"
        "- Ayanamsa: Lahiri\n"
        "- House system: Whole Sign\n"
        "- Node type: Mean\n"
        "- Dasha year: 365.2425 days"
    ),
    contact={
        "name": "Vedic Kundali API",
        "url": "https://github.com/Gagan47raj/vedic-kundali",
    },
    license_info={
        "name": "AGPL-3.0",
        "url": "https://www.gnu.org/licenses/agpl-3.0.html",
    },
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)

app.add_middleware(AccessLogMiddleware)
app.add_middleware(RequestIdMiddleware)
# Added last => outermost, so CORS headers are present on every response,
# including errors. Needed for the React app on another origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)
register_exception_handlers(app)

app.include_router(api_router, prefix="/api/v1")


app.include_router(root_router, prefix="/api/v1")
app.include_router(ai_chat_router, prefix="/api/v1", tags=["ai"])
app.include_router(ai_conversations_router, prefix="/api/v1", tags=["ai"])



@app.get("/health", tags=["health"])
async def root_health() -> dict[str, str]:
    return {"status": "ok"}