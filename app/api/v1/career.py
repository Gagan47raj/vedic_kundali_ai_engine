"""GET /profile/{profile_id}/career-alignment (deterministic, cached)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.v1.deps import get_career_service, get_current_user_id
from app.schemas.career import CareerAlignmentResponse
from app.services.career_service import CareerNotFound, CareerService

router = APIRouter(prefix="/profile", tags=["career"])


@router.get("/{profile_id}/career-alignment", response_model=CareerAlignmentResponse,
            summary="Job vs Business vs Freelance alignment")
async def get_career_alignment(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[CareerService, Depends(get_career_service)],
    refresh: Annotated[bool, Query()] = False,
) -> CareerAlignmentResponse:
    try:
        return await service.get(profile_id=profile_id, user_id=user_id, force=refresh)
    except CareerNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")
