
"""Dependency providers for v1 API routes."""

from typing import Annotated

from fastapi import Depends, Query
from pymongo.asynchronous.database import AsyncDatabase

from app.core.auth import AuthenticatedUser, get_authenticated_user
from app.core.database import get_database
from app.repositories.interpretation_repo import InterpretationRepository
from app.repositories.kundali_repo import KundaliSnapshotRepository
from app.repositories.profile_repo import ProfileRepository
from app.schemas.pagination import PaginationParams
from app.services.chart_service import ChartService
from app.services.compatibility_service import CompatibilityService
from app.services.dasha_service import DashaService
from app.services.interpretation_service import InterpretationService
from app.services.kundali_snapshot_service import KundaliSnapshotService
from app.services.profile_service import ProfileService


def get_profile_repository(
    db: AsyncDatabase = Depends(get_database),
) -> ProfileRepository:
    return ProfileRepository(db)


def get_profile_service(
    repo: ProfileRepository = Depends(get_profile_repository),
) -> ProfileService:
    return ProfileService(repo)


def get_dasha_service(
    profile_service: ProfileService = Depends(get_profile_service),
) -> DashaService:
    return DashaService(profile_service)


def get_chart_service(
    profile_service: ProfileService = Depends(get_profile_service),
) -> ChartService:
    return ChartService(profile_service)


def get_kundali_snapshot_service(
    db: AsyncDatabase = Depends(get_database),
    profile_service: ProfileService = Depends(get_profile_service),
    chart_service: ChartService = Depends(get_chart_service),
    dasha_service: DashaService = Depends(get_dasha_service),
) -> KundaliSnapshotService:
    return KundaliSnapshotService(
        repo=KundaliSnapshotRepository(db),
        profile_service=profile_service,
        chart_service=chart_service,
        dasha_service=dasha_service,
    )


def get_interpretation_service(
    db: AsyncDatabase = Depends(get_database),
    profile_service: ProfileService = Depends(get_profile_service),
    snapshot_service: KundaliSnapshotService = Depends(get_kundali_snapshot_service),
) -> InterpretationService:
    return InterpretationService(
        repo=InterpretationRepository(db),
        profile_service=profile_service,
        snapshot_service=snapshot_service,
    )


def get_compatibility_service(
    profile_service: ProfileService = Depends(get_profile_service),
) -> CompatibilityService:
    return CompatibilityService(profile_service)


async def get_current_user_id(
    user: Annotated[
        AuthenticatedUser,
        Depends(get_authenticated_user),
    ],
) -> str:
    """Return the ID resolved by the authentication layer."""
    return user.user_id


def get_pagination_params(
    skip: Annotated[int, Query(ge=0, le=10000)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    sort_by: str | None = Query(default=None),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
) -> PaginationParams:
    """Reusable pagination dependency."""
    return PaginationParams(
        skip=skip,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
    )
