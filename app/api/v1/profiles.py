"""Profile API routes (v1)."""

from typing import Annotated
from app.api.v1.deps import get_pagination_params
from app.schemas.errors import ERROR_RESPONSES
from app.schemas.pagination import PaginationParams, PaginatedResponse

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.deps import get_current_user_id, get_profile_service
from app.schemas.profile import (
    ProfileCreateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.post(
    "",
    response_model=ProfileResponse,
    status_code=201,
    summary="Create a Kundali profile",
    description="Create a new profile for the authenticated user. "
                "Derives UTC birth datetime from local time and timezone.",
    responses=ERROR_RESPONSES,
)
async def create_profile(
    request: ProfileCreateRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ProfileResponse:
    """Create a new Kundali profile for the authenticated user."""
    return await service.create_profile(user_id=user_id, request=request)




# IMPORTANT: /primary must be registered BEFORE /{profile_id}.
@router.get(
    "/primary",
    response_model=ProfileResponse,
)
async def get_primary_profile(
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ProfileResponse:
    """Return the authenticated user's primary profile."""
    profile = await service.get_primary(user_id=user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No primary profile set for this user.",
        )
    return profile


@router.get(
    "/{profile_id}",
    response_model=ProfileResponse,
)
async def get_profile(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ProfileResponse:
    """Retrieve a single profile owned by the authenticated user."""
    profile = await service.get_profile(profile_id=profile_id, user_id=user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return profile


@router.patch(
    "/{profile_id}",
    response_model=ProfileResponse,
)
async def update_profile(
    profile_id: str,
    request: ProfileUpdateRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ProfileResponse:
    """Partially update a profile owned by the authenticated user."""
    profile = await service.update_profile(
        profile_id=profile_id, user_id=user_id, request=request
    )
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return profile


@router.put(
    "/{profile_id}/primary",
    response_model=ProfileResponse,
)
async def set_primary_profile(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> ProfileResponse:
    """Mark a profile as primary, clearing any existing primary for this user."""
    profile = await service.set_primary(profile_id=profile_id, user_id=user_id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )
    return profile


@router.delete(
    "/{profile_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_profile(
    profile_id: str,
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
) -> None:
    """Delete a profile. If it was primary, the newest remaining profile is promoted."""
    deleted = await service.delete_profile(profile_id=profile_id, user_id=user_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Profile {profile_id} not found.",
        )

@router.get(
    "",
    response_model=PaginatedResponse[ProfileResponse],
)
async def list_profiles(
    user_id: Annotated[str, Depends(get_current_user_id)],
    service: Annotated[ProfileService, Depends(get_profile_service)],
    pagination: Annotated[PaginationParams, Depends(get_pagination_params)],
) -> PaginatedResponse[ProfileResponse]:
    """List all profiles belonging to the authenticated user, newest first."""
    total, items = await service.list_profiles(
        user_id=user_id,
        skip=pagination.skip,
        limit=pagination.limit,
    )
    return PaginatedResponse(
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items,
    )