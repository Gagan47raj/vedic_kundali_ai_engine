"""Dasha service: orchestrates profile loading, Dasha calculation,
and response serialization."""
from datetime import datetime

from app.domain.dasha.vimshottari import (
    MahadashaNode,
    build_dasha_tree,
    calculate_balance,
    find_active_dasha_at,
    flatten_dasha_tree,
    DashaLevel
)

from app.schemas.dasha import TimelinePeriodResponse, TimelineResponse

from app.domain.ephemeris.adapter import sidereal_graha_positions
from app.domain.ephemeris.bridge import profile_to_julian_day
from app.domain.ephemeris.types import Graha
from app.schemas.dasha import (
    ActiveDashaResponse,
    AntardashaResponse,
    DashaPeriodResponse,
    DashaTreeResponse,
    MahadashaResponse,
)
from app.schemas.profile import ProfileResponse
from app.services.profile_service import ProfileService


class DashaService:
    """Orchestrates Dasha tree calculation for a profile."""

    def __init__(self, profile_service: ProfileService) -> None:
        self._profile_service = profile_service

    async def get_dasha_tree(
        self,
        *,
        profile_id: str,
        user_id: str,
        cycles: int = 1,
    ) -> DashaTreeResponse | None:
        """Calculate and serialize the Dasha tree for a profile.

        Returns None if the profile does not exist or belongs to
        another user (tenant isolation enforced by ProfileService).
        """
        profile: ProfileResponse | None = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        moon_longitude = positions[Graha.MOON].longitude

        tree = build_dasha_tree(
            birth_datetime=profile.utc_birth_datetime,
            moon_longitude=moon_longitude,
            cycles=cycles,
        )

        return self._serialize(profile, moon_longitude, tree)

    async def get_active_dasha(
        self,
        *,
        profile_id: str,
        user_id: str,
        at: datetime,
        cycles: int = 1,
    ) -> ActiveDashaResponse | None:
        """Find the active Dasha at a specific datetime.

        Returns None if the profile is not found or if the datetime is
        outside the Dasha tree range (e.g., before birth or beyond the
        generated cycles).
        """
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        moon_longitude = positions[Graha.MOON].longitude

        tree = build_dasha_tree(
            birth_datetime=profile.utc_birth_datetime,
            moon_longitude=moon_longitude,
            cycles=cycles,
        )

        active = find_active_dasha_at(tree, at)
        if active is None:
            return None

        return ActiveDashaResponse(
            profile_id=profile.id,
            query_datetime=at,
            mahadasha=DashaPeriodResponse(
                lord=active.mahadasha.lord.name,
                start_date=active.mahadasha.start_date,
                end_date=active.mahadasha.end_date,
                duration_years=active.mahadasha.duration_years,
                is_balance=active.mahadasha.is_balance,
            ),
            antardasha=DashaPeriodResponse(
                lord=active.antardasha.lord.name,
                start_date=active.antardasha.start_date,
                end_date=active.antardasha.end_date,
                duration_years=active.antardasha.duration_years,
                is_balance=active.antardasha.is_balance,
            ),
            pratyantardasha=DashaPeriodResponse(
                lord=active.pratyantardasha.lord.name,
                start_date=active.pratyantardasha.start_date,
                end_date=active.pratyantardasha.end_date,
                duration_years=active.pratyantardasha.duration_years,
                is_balance=False,
            ),
        )

    @staticmethod
    def _serialize(
        profile: ProfileResponse,
        moon_longitude: float,
        tree: list[MahadashaNode],
    ) -> DashaTreeResponse:
        mahadashas = []
        for md_node in tree:
            md = md_node.period
            antardashas = []
            for ad_node in md_node.antardashas:
                ad = ad_node.period
                pratyantardashas = [
                    DashaPeriodResponse(
                        lord=pd.lord.name,
                        start_date=pd.start_date,
                        end_date=pd.end_date,
                        duration_years=pd.duration_years,
                        is_balance=False,
                    )
                    for pd in ad_node.pratyantardashas
                ]
                antardashas.append(AntardashaResponse(
                    lord=ad.lord.name,
                    mahadasha_lord=ad.mahadasha_lord.name,
                    start_date=ad.start_date,
                    end_date=ad.end_date,
                    duration_years=ad.duration_years,
                    is_balance=ad.is_balance,
                    pratyantardashas=pratyantardashas,
                ))
            mahadashas.append(MahadashaResponse(
                lord=md.lord.name,
                start_date=md.start_date,
                end_date=md.end_date,
                duration_years=md.duration_years,
                is_balance=md.is_balance,
                antardashas=antardashas,
            ))

        return DashaTreeResponse(
            profile_id=profile.id,
            moon_longitude=moon_longitude,
            birth_datetime=profile.utc_birth_datetime,
            mahadashas=mahadashas,
        )

    async def get_timeline(
        self,
        *,
        profile_id: str,
        user_id: str,
        level: DashaLevel | None = None,
        skip: int = 0,
        limit: int = 50,
        cycles: int = 1,
    ) -> TimelineResponse | None:
        """Return a paginated flat Dasha timeline for a profile.

        Returns None if the profile does not exist or belongs to another
        user (tenant isolation).
        """
        profile = await self._profile_service.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        positions = sidereal_graha_positions(jd)
        moon_longitude = positions[Graha.MOON].longitude

        tree = build_dasha_tree(
            birth_datetime=profile.utc_birth_datetime,
            moon_longitude=moon_longitude,
            cycles=cycles,
        )

        all_periods = flatten_dasha_tree(tree, level)
        total = len(all_periods)
        page = all_periods[skip:skip + limit]

        return TimelineResponse(
            profile_id=profile.id,
            level_filter=level.value if level else None,
            total=total,
            skip=skip,
            limit=limit,
            periods=[
                TimelinePeriodResponse(
                    level=p.level.value,
                    lord=p.lord.name,
                    parent_lord=p.parent_lord.name if p.parent_lord else None,
                    grandparent_lord=(
                        p.grandparent_lord.name if p.grandparent_lord else None
                    ),
                    start_date=p.start_date,
                    end_date=p.end_date,
                    duration_years=p.duration_years,
                    is_balance=p.is_balance,
                )
                for p in page
            ],
        )