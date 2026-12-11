"""Transit tools: houses at a datetime, timeline over a range."""

from __future__ import annotations

from datetime import datetime

from app.ai_engine.tools.errors import require_profile
from app.schemas.transit import TransitHousesResponse, TransitTimelineResponse
from app.services.transit_service import TransitService


async def get_transit_houses(
    *,
    transit_service: TransitService,
    profile_id: str,
    user_id: str,
    at: datetime,
) -> TransitHousesResponse:
    result = await transit_service.get_transit_houses(
        profile_id=profile_id, user_id=user_id, target_datetime=at
    )
    return require_profile(result, profile_id=profile_id)


async def get_transit_timeline(
    *,
    transit_service: TransitService,
    profile_id: str,
    user_id: str,
    from_date: datetime,
    to_date: datetime,
    skip: int = 0,
    limit: int = 50,
) -> TransitTimelineResponse:
    result = await transit_service.get_timeline(
        profile_id=profile_id,
        user_id=user_id,
        from_date=from_date,
        to_date=to_date,
        skip=skip,
        limit=limit,
    )
    return require_profile(result, profile_id=profile_id)