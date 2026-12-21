"""Interpretation panel routes.

GET   /profile/{profile_id}/interpretation
PATCH /profile/{profile_id}/timeline/{period_id}/verify

Everything is deterministic and served from the MongoDB cache; no LLM is
involved.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.v1.deps import get_current_user_id, get_interpretation_service
from app.services.interpretation_service import (
    InterpretationNotFound,
    InterpretationService,
    InvalidVerification,
)

router = APIRouter(prefix="/profile", tags=["interpretation"])


class VerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verified_by_user: bool | None = Field(
        default=None,
        description="true = it happened, false = it did not, null = clear.",
    )
    user_note: str | None = Field(default=None, max_length=1000)


class VerifyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    period_id: str
    verified_by_user: bool | None
    user_note: str | None


@router.get(
    "/{profile_id}/interpretation",
    summary="Plain-language interpretation of the whole kundali",
)
async def get_interpretation(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[InterpretationService, Depends(get_interpretation_service)],
    refresh: Annotated[bool, Query(description="Rebuild instead of using the cache")] = False,
) -> dict[str, Any]:
    try:
        return await service.get(
            profile_id=profile_id, user_id=user_id, force=refresh
        )
    except InterpretationNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )


@router.patch(
    "/{profile_id}/timeline/{period_id}/verify",
    response_model=VerifyResponse,
    summary='Answer "Did this happen?" for one period',
)
async def verify_period(
    profile_id: str,
    period_id: str,
    body: VerifyRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[InterpretationService, Depends(get_interpretation_service)],
) -> VerifyResponse:
    try:
        result = await service.verify(
            profile_id=profile_id,
            user_id=user_id,
            period_id=period_id,
            verified=body.verified_by_user,
            note=body.user_note,
        )
    except InterpretationNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile or period not found.",
        )
    except InvalidVerification as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        )
    return VerifyResponse(**result)
