"""Health check router (v1)."""

from fastapi import APIRouter, Response

from app.core.database import check_database_health
from app.domain.transits.cache import get_transit_cache

router = APIRouter()


@router.get(
    "/health",
    summary="Health check",
    description="Returns database, ephemeris, and cache readiness.",
    responses={
        200: {"description": "All systems operational"},
        503: {"description": "One or more subsystems unavailable"},
    },
)
async def health_check(response: Response) -> dict:
    """Readiness probe: reports database, ephemeris, and cache status.

    Returns HTTP 200 when all systems are operational, HTTP 503 otherwise.
    """
    db_ok = await check_database_health()

    # Check ephemeris availability (lightweight: verify .se1 files exist)
    from app.core.config import get_settings
    from pathlib import Path

    settings = get_settings()
    ephe_dir = Path(settings.ephemeris_path)
    ephe_ok = ephe_dir.is_dir() and any(ephe_dir.glob("*.se1"))

    # Check transit cache
    try:
        cache = get_transit_cache()
        cache_ok = True
        cache_stats = cache.stats()
    except RuntimeError:
        cache_ok = False
        cache_stats = {}

    overall_ok = db_ok and ephe_ok and cache_ok

    if overall_ok:
        response.status_code = 200
        return {
            "status": "ok",
            "database": "ok",
            "ephemeris": "ok",
            "cache": "ok",
            "cache_stats": cache_stats,
        }

    response.status_code = 503
    return {
        "status": "degraded",
        "database": "ok" if db_ok else "unreachable",
        "ephemeris": "ok" if ephe_ok else "missing",
        "cache": "ok" if cache_ok else "uninitialized",
    }