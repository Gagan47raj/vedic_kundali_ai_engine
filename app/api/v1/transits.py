"""Transit API routes (v1)."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query,HTTPException, status

from app.api.v1.deps import get_current_user_id,get_profile_service
from app.domain.ephemeris.types import Graha
from app.schemas.transit import TransitPositionsResponse, TransitSignsResponse,TransitHousesResponse, TransitConjunctionsResponse
from app.services.profile_service import ProfileService
from app.services.transit_service import TransitService

from app.schemas.transit import (
    RetrogradeStatusResponse,
    StationsResponse,
)
from app.schemas.transit import IngressesResponse, CacheStatsResponse, HistoricalTransitResponse, TransitTimelineResponse


router = APIRouter(prefix="/transits", tags=["transits"])





def get_transit_service(
    profile_service: ProfileService = Depends(get_profile_service),
) -> TransitService:
    return TransitService(profile_service)


@router.get(
    "/{profile_id}/signs",
    response_model=TransitSignsResponse,
)
async def get_transit_signs(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    at: datetime = Query(..., description="ISO 8601 datetime for transit"),
) -> TransitSignsResponse:
    """Return transit sign comparison for a profile at a datetime."""
    result = await service.get_transit_signs(
        profile_id=profile_id, user_id=user_id, target_datetime=at
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return result

@router.get(
    "/{profile_id}/houses",
    response_model=TransitHousesResponse,
)
async def get_transit_houses(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    at: datetime = Query(..., description="ISO 8601 datetime for transit"),
) -> TransitHousesResponse:
    """Return transit house comparison for a profile at a datetime."""
    result = await service.get_transit_houses(
        profile_id=profile_id, user_id=user_id, target_datetime=at
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return result

@router.get(
    "/{profile_id}/conjunctions",
    response_model=TransitConjunctionsResponse,
)
async def get_transit_conjunctions(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    at: datetime = Query(..., description="ISO 8601 datetime for transit"),
) -> TransitConjunctionsResponse:
    """Return all transit conjunctions over natal planets at a datetime."""
    result = await service.get_transit_conjunctions(
        profile_id=profile_id, user_id=user_id, target_datetime=at
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return result

@router.get(
    "/retrograde",
    response_model=RetrogradeStatusResponse,
)
async def get_retrograde_status(
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    at: datetime = Query(..., description="ISO 8601 datetime"),
) -> RetrogradeStatusResponse:
    """Return retrograde status for all grahas at a datetime."""
    return await service.get_retrograde_status(target_datetime=at)


@router.get(
    "/stations",
    response_model=StationsResponse,
)
async def get_stations(
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    from_date: datetime = Query(..., alias="from", description="Range start"),
    to_date: datetime = Query(..., alias="to", description="Range end"),
    graha: str | None = Query(default=None),
    sample_days: int = Query(default=1, ge=1, le=30),
) -> StationsResponse:
    """Find all stations in a date range.

    Optionally filter by graha name (e.g., 'MERCURY'). Sun and Moon
    are always excluded (never retrograde).
    """
    graha_enum = None
    if graha:
        try:
            graha_enum = Graha[graha.upper()]
        except KeyError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown graha: {graha}",
            )
    return await service.get_stations(
        from_date=from_date,
        to_date=to_date,
        graha=graha_enum,
        sample_days=sample_days,
    )

@router.get(
    "/ingresses",
    response_model=IngressesResponse,
)
async def get_ingresses(
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    from_date: datetime = Query(..., alias="from", description="Range start"),
    to_date: datetime = Query(..., alias="to", description="Range end"),
    graha: str | None = Query(default=None),
    sample_days: int = Query(default=1, ge=1, le=30),
) -> IngressesResponse:
    """Find all sign ingresses in a date range.

    Optionally filter by graha name (e.g., 'JUPITER'). Moon is
    excluded by default (it changes sign every ~2.5 days).
    """
    graha_enum = None
    if graha:
        try:
            graha_enum = Graha[graha.upper()]
        except KeyError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown graha: {graha}",
            )
    return await service.get_ingresses(
        from_date=from_date,
        to_date=to_date,
        graha=graha_enum,
        sample_days=sample_days,
    )

@router.get(
    "/cache/stats",
    response_model=CacheStatsResponse,
)
async def get_cache_stats(
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
) -> CacheStatsResponse:
    """Return transit cache statistics."""
    return service.get_cache_stats()


@router.post(
    "/cache/clear",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def clear_cache(
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
) -> None:
    """Clear the transit cache."""
    service.clear_cache()


@router.get(
    "/{profile_id}/historical",
    response_model=HistoricalTransitResponse,
)
async def get_historical_transits(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    from_date: datetime = Query(..., alias="from", description="Range start"),
    to_date: datetime = Query(..., alias="to", description="Range end"),
    step_days: int = Query(default=1, ge=1, le=30),
) -> HistoricalTransitResponse:
    """Return a historical/future transit summary for a profile."""
    result = await service.get_historical_summary(
        profile_id=profile_id,
        user_id=user_id,
        from_date=from_date,
        to_date=to_date,
        step_days=step_days,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return result

@router.get(
    "/{profile_id}/timeline",
    response_model=TransitTimelineResponse,
)
async def get_transit_timeline(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[TransitService, Depends(get_transit_service)],
    from_date: datetime = Query(..., alias="from", description="Range start"),
    to_date: datetime = Query(..., alias="to", description="Range end"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    sample_days: int = Query(default=1, ge=1, le=30),
) -> TransitTimelineResponse:
    """Return a paginated transit timeline for a profile."""
    result = await service.get_timeline(
        profile_id=profile_id,
        user_id=user_id,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
        sample_days=sample_days,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return result