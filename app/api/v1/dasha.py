"""Dasha API routes (v1)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.v1.deps import get_current_user_id, get_dasha_service
from app.schemas.dasha import ActiveDashaResponse, DashaTreeResponse
from app.services.dasha_service import DashaService

from app.domain.dasha.vimshottari import DashaLevel
from app.schemas.dasha import TimelineResponse
from enum import Enum

router = APIRouter(prefix="/dasha", tags=["dasha"])


@router.get(
    "/{profile_id}/tree",
    response_model=DashaTreeResponse,
)
async def get_dasha_tree(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[DashaService, Depends(get_dasha_service)],
    cycles: int = Query(default=1, ge=1, le=3),
) -> DashaTreeResponse:
    """Return the full Vimshottari Dasha tree for a profile.

    The profile must belong to the authenticated user. Returns 404
    if not found (tenant isolation).
    """
    tree = await service.get_dasha_tree(
        profile_id=profile_id, user_id=user_id, cycles=cycles
    )
    if tree is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return tree

from datetime import datetime


@router.get(
    "/{profile_id}/active",
    response_model=ActiveDashaResponse,
)
async def get_active_dasha(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[DashaService, Depends(get_dasha_service)],
    at: datetime = Query(..., description="ISO 8601 datetime to query"),
    cycles: int = Query(default=1, ge=1, le=3),
) -> ActiveDashaResponse:
    """Return the active Mahadasha/Antardasha/Pratyantardasha at a datetime.

    The profile must belong to the authenticated user. Returns 404
    if the profile is not found or the datetime is outside the
    Dasha tree range (before birth or beyond generated cycles).
    """
    active = await service.get_active_dasha(
        profile_id=profile_id, user_id=user_id, at=at, cycles=cycles
    )
    if active is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"Profile {profile_id} not found, or datetime {at.isoformat()} "
                f"is outside the Dasha tree range."
            ),
        )
    return active

class LevelQuery(str, Enum):
    """Query parameter for Dasha level filtering."""
    MAHADASHA = "mahadasha"
    ANTARDASHA = "antardasha"
    PRATYANTARDASHA = "pratyantardasha"


@router.get(
    "/{profile_id}/timeline",
    response_model=TimelineResponse,
)
async def get_timeline(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[DashaService, Depends(get_dasha_service)],
    level: LevelQuery | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    cycles: int = Query(default=1, ge=1, le=3),
) -> TimelineResponse:
    """Return a paginated flat Dasha timeline for a profile.

    Filter by level (mahadasha, antardasha, pratyantardasha) to
    reduce the result size. Default limit is 50 periods.

    The profile must belong to the authenticated user. Returns 404
    if not found (tenant isolation).
    """
    dasha_level = DashaLevel(level.value) if level else None
    timeline = await service.get_timeline(
        profile_id=profile_id,
        user_id=user_id,
        level=dasha_level,
        skip=skip,
        limit=limit,
        cycles=cycles,
    )
    if timeline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return timeline