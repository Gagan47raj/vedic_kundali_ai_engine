"""Shared fakes for tool tests.

We do not spin up MongoDB or run real ephemeris. Each test builds a
fake service whose get_profile behaviour is scripted, so ownership
decisions are deterministic and fast.
"""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import pytest

from tests.ai_engine.context._fixtures import (
    make_sample_active_dasha,
    make_sample_d1,
    make_sample_transit_houses,
)


AUTH_USER = "user_owner"
OTHER_USER = "user_other"
OWNED_PROFILE = "prof_owned"
OTHER_PROFILE = "prof_other"


class FakeProfileService:
    """Scriptable ProfileService.get_profile."""

    def __init__(self, ownership: dict[str, str]) -> None:
        self._ownership = ownership  # profile_id -> user_id

    async def get_profile(self, *, profile_id: str, user_id: str):
        if self._ownership.get(profile_id) != user_id:
            return None
        return SimpleNamespace(
            id=profile_id,
            user_id=user_id,
            name=f"Name {profile_id}",
            timezone="Asia/Kolkata",
        )


class FakeChartService:
    def __init__(self, profile_service: FakeProfileService) -> None:
        self._ps = profile_service
        self.divisional_calls: list[str] = []

    async def get_d1_chart(self, *, profile_id: str, user_id: str, config=None):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        return make_sample_d1()

    async def get_divisional_chart(
        self, *, profile_id: str, user_id: str, chart_type: str
    ):
        self.divisional_calls.append(chart_type)
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        from app.schemas.divisional import (
            DivisionalChartResponse,
            DivisionalPlacementResponse,
        )
        return DivisionalChartResponse(
            profile_id=profile_id,
            chart_type=chart_type,
            division=int(chart_type[1:]),
            ascendant_sign_index=3,
            ascendant_sign_name="Cancer",
            placements={
                "SUN": DivisionalPlacementResponse(
                    graha="SUN",
                    source_longitude=210.0,
                    source_sign_index=7,
                    source_degree=0.0,
                    divisional_sign_index=7,
                    divisional_sign_name="Scorpio",
                )
            },
            sign_planets={7: ["SUN"]},
        )

    async def get_yogas(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        from app.schemas.yogas import YogasResponse
        return YogasResponse(profile_id=profile_id, total=0, yogas=[])

    async def get_doshas(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        from app.schemas.doshas import DoshasResponse
        return DoshasResponse(profile_id=profile_id, total=0, doshas=[])

    async def get_shadbala(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        from app.schemas.shadbala import ShadbalaPlanetResponse, ShadbalaResponse
        return ShadbalaResponse(
            profile_id=profile_id,
            planets={
                "SUN": ShadbalaPlanetResponse(
                    sthana_bala=1.0, dig_bala=2.0, kala_bala=3.0,
                    cheshta_bala=4.0, naisargika_bala=5.0, drik_bala=6.0,
                    total_rupas=21.0,
                ),
            },
        )

    async def get_bhavabala(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        return SimpleNamespace(profile_id=profile_id, houses={})

    async def get_vimsopaka_bala(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        return SimpleNamespace(profile_id=profile_id, planets={})

    async def get_avastha(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        return SimpleNamespace(profile_id=profile_id, planets={})

    async def get_panchanga(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        return SimpleNamespace(profile_id=profile_id)

    async def get_ashtakavarga_sav(self, *, profile_id: str, user_id: str):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        return SimpleNamespace(profile_id=profile_id)


class FakeDashaService:
    def __init__(self, profile_service: FakeProfileService) -> None:
        self._ps = profile_service

    async def get_active_dasha(self, *, profile_id, user_id, at, cycles=1):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        # Simulate "date out of range" for a year far in the past.
        if at.year < 2000:
            return None
        return make_sample_active_dasha()

    async def get_timeline(
        self, *, profile_id, user_id, level=None, skip=0, limit=50, cycles=1
    ):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        from app.schemas.dasha import TimelineResponse
        return TimelineResponse(
            profile_id=profile_id,
            level_filter=level.value if level else None,
            total=0,
            skip=skip,
            limit=limit,
            periods=[],
        )


class FakeTransitService:
    def __init__(self, profile_service: FakeProfileService) -> None:
        self._ps = profile_service

    async def get_transit_houses(self, *, profile_id, user_id, target_datetime):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        return make_sample_transit_houses()

    async def get_timeline(
        self,
        *,
        profile_id,
        user_id,
        from_date,
        to_date,
        skip=0,
        limit=50,
        sample_days=1,
    ):
        if await self._ps.get_profile(profile_id=profile_id, user_id=user_id) is None:
            return None
        from app.schemas.transit import TransitTimelineResponse
        return TransitTimelineResponse(
            profile_id=profile_id,
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            total=0,
            skip=skip,
            limit=limit,
            events=[],
        )


class FakeCompatibilityService:
    """Raises ValueError for unknown partner, as the real service does.

    On success, returns a schema-valid CompatibilityReportResponse. The
    previous version passed None for ashtakoota/manglik; Pydantic v2
    correctly rejected that, so the fake is fixed to build real nested
    response objects.
    """

    def __init__(self, profile_service: FakeProfileService) -> None:
        self._ps = profile_service

    async def get_full_report(self, *, user_id, request):
        from app.schemas.compatibility import (
            AshtakootaResponse,
            CompatibilityReportResponse,
            ManglikPairResponse,
            ManglikStatusResponse,
        )

        for pid in (request.bride_profile_id, request.groom_profile_id):
            if await self._ps.get_profile(profile_id=pid, user_id=user_id) is None:
                raise ValueError(f"{pid} profile not found")

        ashtakoota = AshtakootaResponse(
            bride_name="A",
            groom_name="B",
            varna=1,
            vashya=2,
            tara=3,
            yoni=4,
            graha_maitri=5,
            gana=6,
            bhakoot=7,
            nadi=8,
            total=36,
        )
        manglik_status = ManglikStatusResponse(
            is_manglik=False,
            severity="none",
            house=None,
            description="Not Manglik",
        )
        manglik = ManglikPairResponse(
            bride_name="A",
            groom_name="B",
            bride_status=manglik_status,
            groom_status=manglik_status,
            compatibility="good",
            recommendation="proceed",
        )
        return CompatibilityReportResponse(
            bride_name="A",
            groom_name="B",
            ashtakoota=ashtakoota,
            manglik=manglik,
            overall_verdict="ok",
            recommendation="ok",
        )


@pytest.fixture
def profile_service() -> FakeProfileService:
    return FakeProfileService(
        {
            OWNED_PROFILE: AUTH_USER,
            OTHER_PROFILE: AUTH_USER,
        }
    )


@pytest.fixture
def chart_service(profile_service) -> FakeChartService:
    return FakeChartService(profile_service)


@pytest.fixture
def dasha_service(profile_service) -> FakeDashaService:
    return FakeDashaService(profile_service)


@pytest.fixture
def transit_service(profile_service) -> FakeTransitService:
    return FakeTransitService(profile_service)


@pytest.fixture
def compatibility_service(profile_service) -> FakeCompatibilityService:
    return FakeCompatibilityService(profile_service)