"""Shared fixtures for context-builder tests.

Builds real schema instances using the actual Pydantic models from
app.schemas, matching the API contracts confirmed in Phase 0.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.schemas.chart import (
    AspectInfo,
    AscendantInfoResponse,
    CombustionInfo,
    ConjunctionInfo,
    ConventionsUsed,
    D1ChartResponse,
    DignityInfo,
    HouseInfoResponse,
    PlanetInfo,
    SignInfoResponse,
)
from app.schemas.dasha import ActiveDashaResponse, DashaPeriodResponse
from app.schemas.transit import TransitHouseResponse, TransitHousesResponse


def _planet(
    graha: str,
    sign_index: int,
    sign_name: str,
    house: int,
    nakshatra: str,
    pada: int,
    *,
    retro: bool = False,
    primary_dignity: str = "neutral",
    combust: bool = False,
) -> PlanetInfo:
    return PlanetInfo(
        graha=graha,
        longitude=float(sign_index * 30) + 5.0,
        sign_index=sign_index,
        sign_name=sign_name,
        degree_in_sign=5.0,
        house_number=house,
        nakshatra_name=nakshatra,
        pada=pada,
        is_retrograde=retro,
        dignity=DignityInfo(
            states=[],
            primary=primary_dignity,
            is_exalted=primary_dignity == "exalted",
            is_debilitated=primary_dignity == "debilitated",
            is_own_sign=primary_dignity == "own",
            is_mool_trikona=primary_dignity == "mool_trikona",
            exaltation_strength=0.0,
        ),
        combustion=CombustionInfo(
            is_combust=combust,
            separation=0.0,
            orb=0.0,
            reason="test",
        ),
    )


@pytest.fixture
def sample_d1() -> D1ChartResponse:
    """A minimal but schema-complete D1 using the real response model."""
    sun = _planet("SUN", 7, "Scorpio", 5, "Vishakha", 4)
    moon = _planet("MOON", 3, "Cancer", 1, "Pushya", 2)
    saturn = _planet(
        "SATURN", 11, "Pisces", 9, "Uttara Bhadrapada", 1,
        retro=True, primary_dignity="neutral",
    )
    rahu = _planet("RAHU", 3, "Cancer", 1, "Pushya", 2)

    planets = {p.graha: p for p in (sun, moon, saturn, rahu)}

    houses = {
        1: HouseInfoResponse(
            house_number=1, sign_index=3, sign_name="Cancer",
            house_lord="Moon", planets=["MOON", "RAHU"],
        ),
        5: HouseInfoResponse(
            house_number=5, sign_index=7, sign_name="Scorpio",
            house_lord="Mars", planets=["SUN"],
        ),
        9: HouseInfoResponse(
            house_number=9, sign_index=11, sign_name="Pisces",
            house_lord="Jupiter", planets=["SATURN"],
        ),
    }
    signs = {
        3: SignInfoResponse(sign_index=3, sign_name="Cancer", planets=["MOON", "RAHU"]),
        7: SignInfoResponse(sign_index=7, sign_name="Scorpio", planets=["SUN"]),
        11: SignInfoResponse(sign_index=11, sign_name="Pisces", planets=["SATURN"]),
    }
    conjunctions = [
        ConjunctionInfo(
            sign_index=3, sign_name="Cancer", house_number=1,
            planets=["MOON", "RAHU"], is_stellium=False,
        )
    ]
    aspects = [
        AspectInfo(
            aspecting_planet="SATURN",
            aspect_type="7th",
            aspected_house=3,
            aspected_sign_index=5,
            aspected_sign_name="Virgo",
            aspected_planets=[],
        )
    ]

    return D1ChartResponse(
        schema_version="1.0",
        profile_id="prof_test",
        ascendant=AscendantInfoResponse(
            longitude=114.83,
            sign_index=3,
            sign_name="Cancer",
            degree_in_sign=24.83,
        ),
        conventions_used=ConventionsUsed(
            ayanamsa="LAHIRI",
            node_type="mean",
            house_system="WHOLE_SIGN",
            zodiac="SIDEREAL",
        ),
        planets=planets,
        houses=houses,
        signs=signs,
        conjunctions=conjunctions,
        aspects=aspects,
    )


@pytest.fixture
def sample_active_dasha() -> ActiveDashaResponse:
    """Uses the confirmed aware-datetime contract."""
    return ActiveDashaResponse(
        schema_version="1.0",
        profile_id="prof_test",
        query_datetime=datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc),
        mahadasha=DashaPeriodResponse(
            lord="JUPITER",
            start_date=datetime(2019, 1, 27, 16, 11, 46, tzinfo=timezone.utc),
            end_date=datetime(2035, 1, 27, 13, 18, 58, tzinfo=timezone.utc),
            duration_years=16.0,
            is_balance=False,
        ),
        antardasha=DashaPeriodResponse(
            lord="VENUS",
            start_date=datetime(2026, 12, 9, 21, 58, 48, tzinfo=timezone.utc),
            end_date=datetime(2029, 8, 9, 21, 30, 0, tzinfo=timezone.utc),
            duration_years=2.6666,
            is_balance=False,
        ),
        pratyantardasha=DashaPeriodResponse(
            lord="VENUS",
            start_date=datetime(2026, 12, 9, 21, 58, 48, tzinfo=timezone.utc),
            end_date=datetime(2027, 5, 21, 5, 54, 0, tzinfo=timezone.utc),
            duration_years=0.4444,
            is_balance=False,
        ),
    )


@pytest.fixture
def sample_transit_houses() -> TransitHousesResponse:
    """Transit target_datetime is a *string* in the actual schema."""
    return TransitHousesResponse(
        schema_version="1.0",
        profile_id="prof_test",
        target_datetime="2026-12-11T03:30:00+00:00",
        natal_ascendant_sign_index=3,
        reports=[
            TransitHouseResponse(
                graha="SATURN",
                natal_house=10,
                natal_sign_index=0,
                transit_house=9,
                transit_sign_index=11,
                transit_sign_name="Pisces",
                transit_sign_lord="Jupiter",
                house_lord="Jupiter",
            ),
            TransitHouseResponse(
                graha="JUPITER",
                natal_house=6,
                natal_sign_index=3,
                transit_house=6,
                transit_sign_index=3,
                transit_sign_name="Cancer",
                transit_sign_lord="Moon",
                house_lord="Moon",
            ),
        ],
    )