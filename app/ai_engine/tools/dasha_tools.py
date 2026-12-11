"""Dasha tools: active period and timeline."""

from __future__ import annotations

from datetime import datetime

from app.ai_engine.tools.errors import require_dasha_at, require_profile
from app.domain.dasha.vimshottari import DashaLevel
from app.schemas.dasha import ActiveDashaResponse, TimelineResponse
from app.services.dasha_service import DashaService
from app.services.profile_service import ProfileService


async def get_active_dasha(
    *,
    dasha_service: DashaService,
    profile_service: ProfileService,
    profile_id: str,
    user_id: str,
    at: datetime,
) -> ActiveDashaResponse:
    """Return the active Mahadasha/Antardasha/Pratyantardasha.

    get_active_dasha returns None both for missing profiles and for
    out-of-range datetimes. We confirm the profile exists first so the
    two cases map to distinct errors (404 vs 422).
    """
    profile = await profile_service.get_profile(
        profile_id=profile_id, user_id=user_id
    )
    require_profile(profile, profile_id=profile_id)

    result = await dasha_service.get_active_dasha(
        profile_id=profile_id, user_id=user_id, at=at
    )
    return require_dasha_at(result, profile_id=profile_id, at=at)


async def get_dasha_timeline(
    *,
    dasha_service: DashaService,
    profile_id: str,
    user_id: str,
    level: DashaLevel | None = None,
    skip: int = 0,
    limit: int = 50,
) -> TimelineResponse:
    """Return a paginated flat Dasha timeline."""
    result = await dasha_service.get_timeline(
        profile_id=profile_id,
        user_id=user_id,
        level=level,
        skip=skip,
        limit=limit,
    )
    return require_profile(result, profile_id=profile_id)