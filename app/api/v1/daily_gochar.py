"""GET /profile/{id}/daily-gochar (cached once per day)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.deps import get_current_user_id, get_daily_gochar_service
from app.schemas.daily_gochar import DailyGocharResponse
from app.services.daily_gochar_service import DailyGocharService
from app.services.timing_services import TimingNotFound

router = APIRouter(prefix="/profile", tags=["daily-gochar"])


@router.get("/{profile_id}/daily-gochar", response_model=DailyGocharResponse,
            summary="Today's personalised Panchang and transit insight")
async def get_daily_gochar(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[DailyGocharService, Depends(get_daily_gochar_service)],
) -> DailyGocharResponse:
    try:
        return await service.get(profile_id=profile_id, user_id=user_id)
    except TimingNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")
