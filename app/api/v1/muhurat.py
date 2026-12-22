"""POST /profile/{id}/muhurat and GET /profile/{id}/upay."""

from __future__ import annotations

from typing import Annotated

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.v1.deps import get_current_user_id, get_intraday_service, get_muhurat_service, get_upay_service
from app.schemas.intraday import IntradayResponse
from app.schemas.muhurat import MuhuratRequest, MuhuratResponse, UpayResponse
from app.services.timing_services import (
    IntradayService, MuhuratService, TimingInputError, TimingNotFound, UpayService,
)

router = APIRouter(prefix="/profile", tags=["muhurat"])


@router.post("/{profile_id}/muhurat", response_model=MuhuratResponse,
             summary="Top 5 auspicious windows for an event")
async def find_muhurat(
    profile_id: str, body: MuhuratRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[MuhuratService, Depends(get_muhurat_service)],
) -> MuhuratResponse:
    try:
        return await service.find(profile_id=profile_id, user_id=user_id, req=body)
    except TimingNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")
    except TimingInputError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))


@router.get("/{profile_id}/upay", response_model=UpayResponse,
            summary="Suggested practical remedies for flagged doshas / weak planets / hard periods")
async def get_upay(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[UpayService, Depends(get_upay_service)],
) -> UpayResponse:
    try:
        return await service.get(profile_id=profile_id, user_id=user_id)
    except TimingNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")


@router.get("/{profile_id}/intraday-timing", response_model=IntradayResponse,
            summary="Personalised Hora and Choghadiya for a date")
async def get_intraday_timing(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[IntradayService, Depends(get_intraday_service)],
    day: Annotated[date | None, Query(alias="date")] = None,
    lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
    lng: Annotated[float | None, Query(ge=-180, le=180)] = None,
) -> IntradayResponse:
    if (lat is None) != (lng is None):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Provide both lat and lng, or neither")
    try:
        return await service.get(profile_id=profile_id, user_id=user_id, day=day, lat=lat, lng=lng)
    except TimingNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")
    except TimingInputError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
