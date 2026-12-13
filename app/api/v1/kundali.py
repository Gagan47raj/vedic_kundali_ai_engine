"""Kundali snapshot routes: the "Refresh kundali" button talks to these."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.api.v1.deps import get_current_user_id, get_kundali_snapshot_service
from app.services.kundali_snapshot_service import (
    KundaliSnapshotService,
    SnapshotCalculationError,
)

router = APIRouter(prefix="/profile", tags=["kundali"])


class KundaliStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exists: bool
    is_stale: bool
    calculated_at: datetime | None


@router.post(
    "/{profile_id}/kundali/refresh",
    response_model=KundaliStatusResponse,
    summary="Recalculate and store this profile's kundali",
)
async def refresh_kundali(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[KundaliSnapshotService, Depends(get_kundali_snapshot_service)],
) -> KundaliStatusResponse:
    """Re-run all calculations from the profile's CURRENT birth details
    and overwrite the stored snapshot. Call after editing DOB/time/place,
    or whenever the user taps Refresh."""
    try:
        snap = await service.refresh(profile_id=profile_id, user_id=user_id)
    except SnapshotCalculationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    if snap is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return KundaliStatusResponse(
        exists=True, is_stale=False, calculated_at=snap.calculated_at
    )


@router.get(
    "/{profile_id}/kundali/status",
    response_model=KundaliStatusResponse,
    summary="Is a stored kundali present and up to date?",
)
async def kundali_status(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[KundaliSnapshotService, Depends(get_kundali_snapshot_service)],
) -> KundaliStatusResponse:
    info = await service.status(profile_id=profile_id, user_id=user_id)
    if info is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return KundaliStatusResponse(**info)
