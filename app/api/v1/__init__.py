"""API v1 package."""

from fastapi import APIRouter

from app.api.v1 import (
    auth, career, charts, daily_gochar, muhurat, compatibility, dasha, health, interpretation, profiles, transits,
    cosmic, kundali,
)
from app.schemas.api import ApiRootResponse, EndpointInfo

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(profiles.router, tags=["profiles"])
api_router.include_router(kundali.router,tags=["kundali"])
api_router.include_router(charts.router, tags=["charts"])
api_router.include_router(dasha.router, tags=["dasha"])
api_router.include_router(transits.router, tags=["transits"])
api_router.include_router(compatibility.router, tags=["compatibility"])
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(cosmic.router, tags=["cosmic"])
api_router.include_router(interpretation.router, tags=["interpretation"])
api_router.include_router(career.router, tags=["career"])
api_router.include_router(daily_gochar.router, tags=["daily-gochar"])
api_router.include_router(muhurat.router, tags=["muhurat"])

root_router = APIRouter()


# Hardcoded endpoint list. Stable, no runtime inspection.
ENDPOINT_LIST: list[EndpointInfo] = [
    EndpointInfo(path="/api/v1/health", method="GET", description="Health check", tags=["health"]),
    EndpointInfo(path="/api/v1/profiles", method="GET", description="List profiles", tags=["profiles"]),
    EndpointInfo(path="/api/v1/profiles", method="POST", description="Create profile", tags=["profiles"]),
    EndpointInfo(path="/api/v1/profiles/{profile_id}", method="GET", description="Get profile", tags=["profiles"]),
    EndpointInfo(path="/api/v1/profiles/{profile_id}", method="PATCH", description="Update profile", tags=["profiles"]),
    EndpointInfo(path="/api/v1/profiles/{profile_id}", method="DELETE", description="Delete profile", tags=["profiles"]),
    EndpointInfo(path="/api/v1/charts/{profile_id}/d1", method="GET", description="D1 chart", tags=["charts"]),
    EndpointInfo(path="/api/v1/dasha/{profile_id}/tree", method="GET", description="Dasha tree", tags=["dasha"]),
    EndpointInfo(path="/api/v1/dasha/{profile_id}/active", method="GET", description="Active dasha", tags=["dasha"]),
    EndpointInfo(path="/api/v1/dasha/{profile_id}/timeline", method="GET", description="Dasha timeline", tags=["dasha"]),
    EndpointInfo(path="/api/v1/transits/positions", method="GET", description="Transit positions", tags=["transits"]),
    EndpointInfo(path="/api/v1/transits/{profile_id}/signs", method="GET", description="Transit signs", tags=["transits"]),
    EndpointInfo(path="/api/v1/compatibility/ashtakoota", method="POST", description="Ashtakoota", tags=["compatibility"]),
    EndpointInfo(path="/api/v1/compatibility/manglik", method="POST", description="Manglik", tags=["compatibility"]),
    EndpointInfo(path="/api/v1/compatibility/report", method="POST", description="Full report", tags=["compatibility"]),
    EndpointInfo(path="/api/v1/cosmic/health", method="GET", description="Cosmic API health check", tags=["cosmic"],),

EndpointInfo(
    path="/api/v1/cosmic/heliocentric",
    method="GET",
    description="Heliocentric planetary positions",
    tags=["cosmic"],
),

EndpointInfo(
    path="/api/v1/cosmic/geocentric",
    method="GET",
    description="Geocentric planetary positions",
    tags=["cosmic"],
),
EndpointInfo(
    path="/api/v1/cosmic/orbital-elements",
    method="GET",
    description="Planetary orbital elements",
    tags=["cosmic"],
),
EndpointInfo(
    path="/api/v1/cosmic/ephemeris",
    method="GET",
    description="Ephemeris time series",
    tags=["cosmic"],
),
]


@root_router.get("/", response_model=ApiRootResponse, tags=["root"])
async def api_root() -> ApiRootResponse:
    """List all available API endpoints."""
    return ApiRootResponse(
        name="Vedic Kundali API",
        version="v1",
        description="Deterministic Vedic astrology calculation engine.",
        endpoints=ENDPOINT_LIST,
    )