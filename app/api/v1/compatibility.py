"""Compatibility API routes (v1)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.compatibility import ManglikPairResponse
from app.schemas.compatibility import CompatibilityReportResponse

from app.api.v1.deps import get_compatibility_service, get_current_user_id
from app.schemas.compatibility import (
    AshtakootaRequest,
    AshtakootaResponse,
)
from app.services.compatibility_service import CompatibilityService

router = APIRouter(prefix="/compatibility", tags=["compatibility"])


@router.post(
    "/ashtakoota",
    response_model=AshtakootaResponse,
)
async def compute_ashtakoota(
    request: AshtakootaRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[
        CompatibilityService, Depends(get_compatibility_service)
    ],
) -> AshtakootaResponse:
    """Compute Ashtakoota for a pair.

    Accepts either profile IDs (both must belong to the user) or
    raw birth data for either side.
    """
    try:
        return await service.compute_ashtakoota(
            user_id=user_id, request=request
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

@router.post(
    "/manglik",
    response_model=ManglikPairResponse,
)
async def compute_manglik(
    request: AshtakootaRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[CompatibilityService, Depends(get_compatibility_service)],
) -> ManglikPairResponse:
    """Compute Manglik compatibility for a pair."""
    try:
        return await service.compute_manglik(
            user_id=user_id, request=request
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

@router.post(
    "/report",
    response_model=CompatibilityReportResponse,
)
async def get_full_report(
    request: AshtakootaRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[CompatibilityService, Depends(get_compatibility_service)],
) -> CompatibilityReportResponse:
    """Return the full compatibility report for a pair."""
    try:
        return await service.get_full_report(
            user_id=user_id, request=request
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )