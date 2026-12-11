
"""Transit service: orchestrates transit calculations."""

from datetime import datetime

from app.domain.charts.d1 import house_for_sign
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.adapter import (
    sidereal_ascendant,
    sidereal_graha_positions,
)
from app.domain.ephemeris.bridge import profile_to_julian_day
from app.domain.ephemeris.types import Graha
from app.domain.transits.cache import get_transit_cache
from app.domain.transits.conjunctions import transit_conjunctions_at
from app.domain.transits.historical import build_historical_summary
from app.domain.transits.houses import transit_houses_at
from app.domain.transits.ingresses import (
    find_all_ingresses_in_range,
    find_ingresses_in_range,
)
from app.domain.transits.positions import (
    transit_positions_at,
    transit_retrograde_at,
)
from app.domain.transits.retrograde import (
    find_all_stations_in_range,
    find_stations_in_range,
)
from app.domain.transits.signs import transit_signs_at
from app.domain.transits.timeline import build_transit_timeline
from app.domain.veda.sign import longitude_to_sign
from app.schemas.transit import (
    CacheStatsResponse,
    HistoricalTransitDayResponse,
    HistoricalTransitResponse,
    IngressResponse,
    IngressesResponse,
    RetrogradeStatusResponse,
    StationResponse,
    StationsResponse,
    TimelineEventResponse,
    TransitConjunctionResponse,
    TransitConjunctionsResponse,
    TransitHouseResponse,
    TransitHousesResponse,
    TransitPositionResponse,
    TransitPositionsResponse,
    TransitSignResponse,
    TransitSignsResponse,
    TransitTimelineResponse,
)
from app.services.profile_service import ProfileService


class TransitService:
    """Orchestrates transit position calculations."""

    def __init__(self, profile_service: ProfileService) -> None:
        self._profile_service = profile_service

    def get_positions(
        self,
        *,
        target_datetime: datetime,
        config: AstrologyConfig | None = None,
    ) -> TransitPositionsResponse:
        """Calculate transit positions at a datetime."""
        if config is None:
            config = AstrologyConfig()

        positions = transit_positions_at(target_datetime, config)
        retrogrades = transit_retrograde_at(target_datetime, config)

        serialized: dict[str, TransitPositionResponse] = {}

        for graha, pos in positions.items():
            sign = longitude_to_sign(pos.longitude)

            serialized[graha.name] = TransitPositionResponse(
                graha=graha.name,
                longitude=pos.longitude,
                sign_index=sign.sign_index,
                sign_name=sign.sign_name,
                degree_in_sign=sign.degree_in_sign,
                is_retrograde=retrogrades[graha],
            )

        return TransitPositionsResponse(
            target_datetime=target_datetime.isoformat(),
            ayanamsa="LAHIRI",
            node_type=config.node_type.value,
            positions=serialized,
        )

    async def get_retrograde_status(
        self,
        *,
        target_datetime: datetime,
        config: AstrologyConfig | None = None,
    ) -> RetrogradeStatusResponse:
        """Return retrograde status for all grahas at a datetime."""
        retrogrades = transit_retrograde_at(target_datetime, config)

        return RetrogradeStatusResponse(
            target_datetime=target_datetime.isoformat(),
            retrogrades={
                graha.name: status
                for graha, status in retrogrades.items()
            },
        )

    async def get_stations(
        self,
        *,
        from_date: datetime,
        to_date: datetime,
        graha: Graha | None = None,
        sample_days: int = 1,
    ) -> StationsResponse:
        """Find all stations in a date range.

        If graha is None, returns stations for all retrograde-capable
        planets. Sun and Moon are excluded (never retrograde).
        """
        if graha is not None:
            if graha in (Graha.SUN, Graha.MOON):
                stations = []
            else:
                stations = find_stations_in_range(
                    graha, from_date, to_date, sample_days
                )
        else:
            stations = find_all_stations_in_range(
                from_date, to_date, sample_days
            )

        return StationsResponse(
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            stations=[
                StationResponse(
                    graha=station.graha.name,
                    station_date=station.station_date.isoformat(),
                    station_type=station.station_type,
                    sign_index=station.sign_index,
                    sign_name=station.sign_name,
                )
                for station in stations
            ],
        )

    async def get_ingresses(
        self,
        *,
        from_date: datetime,
        to_date: datetime,
        graha: Graha | None = None,
        sample_days: int = 1,
    ) -> IngressesResponse:
        """Find all sign ingresses in a date range.

        If graha is None, returns ingresses for all planets (excluding Moon).
        """
        if graha is not None:
            if graha == Graha.MOON:
                ingresses = []
            else:
                ingresses = find_ingresses_in_range(
                    graha, from_date, to_date, sample_days
                )
        else:
            ingresses = find_all_ingresses_in_range(
                from_date, to_date, sample_days
            )

        return IngressesResponse(
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            ingresses=[
                IngressResponse(
                    graha=ingress.graha.name,
                    ingress_date=ingress.ingress_date.isoformat(),
                    from_sign_index=ingress.from_sign_index,
                    from_sign_name=ingress.from_sign_name,
                    to_sign_index=ingress.to_sign_index,
                    to_sign_name=ingress.to_sign_name,
                    direction=ingress.direction,
                )
                for ingress in ingresses
            ],
        )

    async def get_transit_conjunctions(
        self,
        *,
        profile_id: str,
        user_id: str,
        target_datetime: datetime,
    ) -> TransitConjunctionsResponse | None:
        """Find all transit conjunctions over natal planets."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id,
            user_id=user_id,
        )

        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        natal_positions = sidereal_graha_positions(jd)
        natal_asc = sidereal_ascendant(
            jd,
            profile.latitude,
            profile.longitude,
        )

        conjunctions = transit_conjunctions_at(
            natal_positions,
            natal_asc.sign_index,
            target_datetime,
        )

        return TransitConjunctionsResponse(
            profile_id=profile.id,
            target_datetime=target_datetime.isoformat(),
            conjunctions=[
                TransitConjunctionResponse(
                    transit_graha=conjunction.transit_graha.name,
                    natal_graha=conjunction.natal_graha.name,
                    sign_index=conjunction.sign_index,
                    sign_name=conjunction.sign_name,
                    house_number=conjunction.house_number,
                    transit_sign_lord=conjunction.transit_sign_lord,
                )
                for conjunction in conjunctions
            ],
        )

    async def get_transit_signs(
        self,
        *,
        profile_id: str,
        user_id: str,
        target_datetime: datetime,
    ) -> TransitSignsResponse | None:
        """Calculate transit sign comparison for a profile.

        Returns None if the profile does not exist or belongs to
        another user (tenant isolation).
        """
        profile = await self._profile_service.get_profile(
            profile_id=profile_id,
            user_id=user_id,
        )

        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        natal_positions = sidereal_graha_positions(jd)

        reports = transit_signs_at(
            natal_positions,
            target_datetime,
        )

        return TransitSignsResponse(
            profile_id=profile.id,
            target_datetime=target_datetime.isoformat(),
            reports=[
                TransitSignResponse(
                    graha=report.graha.name,
                    natal_sign_index=report.natal_sign_index,
                    natal_sign_name=report.natal_sign_name,
                    transit_sign_index=report.transit_sign_index,
                    transit_sign_name=report.transit_sign_name,
                    transit_sign_lord=report.transit_sign_lord,
                    is_same_sign=report.is_same_sign,
                    is_opposite_sign=report.is_opposite_sign,
                )
                for report in reports
            ],
        )

    async def get_transit_houses(
        self,
        *,
        profile_id: str,
        user_id: str,
        target_datetime: datetime,
    ) -> TransitHousesResponse | None:
        """Calculate transit house comparison for a profile.

        Returns None if the profile does not exist or belongs to
        another user (tenant isolation).
        """
        profile = await self._profile_service.get_profile(
            profile_id=profile_id,
            user_id=user_id,
        )

        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        natal_positions = sidereal_graha_positions(jd)
        natal_asc = sidereal_ascendant(
            jd,
            profile.latitude,
            profile.longitude,
        )

        reports = transit_houses_at(
            natal_positions,
            natal_asc.sign_index,
            target_datetime,
        )

        return TransitHousesResponse(
            profile_id=profile.id,
            target_datetime=target_datetime.isoformat(),
            natal_ascendant_sign_index=natal_asc.sign_index,
            reports=[
                TransitHouseResponse(
                    graha=report.graha.name,
                    natal_house=report.natal_house,
                    natal_sign_index=report.natal_sign_index,
                    transit_house=report.transit_house,
                    transit_sign_index=report.transit_sign_index,
                    transit_sign_name=report.transit_sign_name,
                    transit_sign_lord=report.transit_sign_lord,
                    house_lord=report.house_lord,
                )
                for report in reports
            ],
        )

    def get_cache_stats(self) -> CacheStatsResponse:
        """Return transit cache statistics."""
        cache = get_transit_cache()
        stats = cache.stats()

        return CacheStatsResponse(**stats)

    def clear_cache(self) -> None:
        """Clear the transit cache."""
        get_transit_cache().clear()

    async def get_historical_summary(
        self,
        *,
        profile_id: str,
        user_id: str,
        from_date: datetime,
        to_date: datetime,
        step_days: int = 1,
    ) -> HistoricalTransitResponse | None:
        """Build a historical/future transit summary for a profile."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id,
            user_id=user_id,
        )

        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        natal_asc = sidereal_ascendant(
            jd,
            profile.latitude,
            profile.longitude,
        )

        cache = get_transit_cache()

        days = build_historical_summary(
            from_date,
            to_date,
            natal_asc.sign_index,
            step_days,
            cache=cache,
        )

        return HistoricalTransitResponse(
            profile_id=profile.id,
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            natal_ascendant_sign_index=natal_asc.sign_index,
            days=[
                HistoricalTransitDayResponse(
                    date=day.date.isoformat(),
                    signs={
                        graha.name: sign
                        for graha, sign in day.signs.items()
                    },
                    houses={
                        graha.name: house
                        for graha, house in day.houses.items()
                    },
                    retrogrades={
                        graha.name: retrograde
                        for graha, retrograde in day.retrogrades.items()
                    },
                )
                for day in days
            ],
        )

    async def get_timeline(
        self,
        *,
        profile_id: str,
        user_id: str,
        from_date: datetime,
        to_date: datetime,
        skip: int = 0,
        limit: int = 50,
        sample_days: int = 1,
    ) -> TransitTimelineResponse | None:
        """Return a paginated transit timeline for a profile."""
        profile = await self._profile_service.get_profile(
            profile_id=profile_id,
            user_id=user_id,
        )

        if profile is None:
            return None

        jd = profile_to_julian_day(profile)
        natal_positions = sidereal_graha_positions(jd)
        natal_asc = sidereal_ascendant(
            jd,
            profile.latitude,
            profile.longitude,
        )

        events = build_transit_timeline(
            natal_positions,
            natal_asc.sign_index,
            from_date,
            to_date,
            sample_days,
        )

        total = len(events)
        page = events[skip : skip + limit]

        return TransitTimelineResponse(
            profile_id=profile.id,
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            total=total,
            skip=skip,
            limit=limit,
            events=[
                TimelineEventResponse(
                    event_type=event.event_type,
                    event_date=event.event_date.isoformat(),
                    graha=event.graha.name,
                    description=event.description,
                    sign_index=event.sign_index,
                    sign_name=event.sign_name,
                    house_number=event.house_number,
                    natal_graha=(
                        event.natal_graha.name
                        if event.natal_graha
                        else None
                    ),
                    direction=event.direction,
                )
                for event in page
            ],
        )
