"""Context builder tests against real API schemas.

Fixtures are imported directly from _fixtures, not resolved through
conftest, so this module is immune to any pyproject.toml pytest config
that might disrupt conftest discovery.
"""

from __future__ import annotations

from datetime import timezone

import pytest

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.exceptions import MissingChartDataError
from tests.ai_engine.context._fixtures import (
    make_sample_active_dasha,
    make_sample_d1,
    make_sample_transit_houses,
)


def test_build_with_d1_only():
    d1 = make_sample_d1()
    ctx = ContextBuilder().build(profile_timezone="Asia/Kolkata", d1=d1)
    assert ctx.calculation_metadata.timezone == "Asia/Kolkata"
    assert ctx.calculation_metadata.ayanamsa == "LAHIRI"
    assert ctx.calculation_metadata.house_system == "WHOLE_SIGN"
    assert ctx.calculation_metadata.zodiac == "SIDEREAL"
    assert ctx.calculation_metadata.node_type == "mean"
    assert ctx.calculation_metadata.generated_at.tzinfo is not None

    assert ctx.natal_chart.ascendant.sign_name == "Cancer"
    assert ctx.natal_chart.ascendant.degree_in_sign == pytest.approx(24.83)
    assert "SUN" in ctx.natal_chart.planets
    assert ctx.natal_chart.planets["SATURN"].is_retrograde is True
    assert ctx.natal_chart.planets["MOON"].house_number == 1
    assert ctx.natal_chart.houses[1].house_lord == "Moon"
    assert ctx.natal_chart.houses[1].planets == ["MOON", "RAHU"]
    assert len(ctx.natal_chart.conjunctions) == 1
    assert len(ctx.natal_chart.aspects) == 1

    assert ctx.current_dasha is None
    assert ctx.current_transits is None
    assert ctx.data_availability.d1_available is True
    assert ctx.data_availability.dasha_available is False
    assert ctx.data_availability.transits_available is False
    assert ctx.data_used == ["D1"]


def test_build_with_d1_and_dasha():
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata",
        d1=make_sample_d1(),
        active_dasha=make_sample_active_dasha(),
    )
    assert ctx.current_dasha is not None
    assert ctx.current_dasha.mahadasha.lord == "JUPITER"
    assert ctx.current_dasha.antardasha.lord == "VENUS"
    assert ctx.current_dasha.pratyantardasha.lord == "VENUS"
    assert ctx.current_dasha.query_datetime.tzinfo is not None
    assert ctx.current_dasha.mahadasha.start_date.tzinfo is not None
    assert ctx.data_availability.dasha_available is True
    assert "ACTIVE_DASHA" in ctx.data_used


def test_build_with_d1_dasha_and_transits():
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata",
        d1=make_sample_d1(),
        active_dasha=make_sample_active_dasha(),
        transit_houses=make_sample_transit_houses(),
    )
    assert ctx.current_transits is not None
    assert ctx.current_transits.target_datetime.tzinfo is not None
    assert ctx.current_transits.raw_target_datetime == "2026-12-11T03:30:00+00:00"
    assert ctx.current_transits.natal_ascendant_sign_index == 3
    assert len(ctx.current_transits.reports) == 2
    saturn_report = next(
        r for r in ctx.current_transits.reports if r.graha == "SATURN"
    )
    assert saturn_report.transit_house == 9
    assert saturn_report.transit_sign_name == "Pisces"
    assert ctx.data_used == ["D1", "ACTIVE_DASHA", "TRANSIT_HOUSES"]


def test_missing_d1_raises():
    with pytest.raises(MissingChartDataError):
        ContextBuilder().build(profile_timezone="Asia/Kolkata", d1=None)


def test_invalid_timezone_raises():
    with pytest.raises(MissingChartDataError):
        ContextBuilder().build(
            profile_timezone="Not/AZone", d1=make_sample_d1()
        )


def test_transit_datetime_without_offset_is_utc():
    from app.schemas.transit import TransitHousesResponse

    th = TransitHousesResponse(
        schema_version="1.0",
        profile_id="prof_test",
        target_datetime="2026-12-11T03:30:00",
        natal_ascendant_sign_index=3,
        reports=[],
    )
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata",
        d1=make_sample_d1(),
        transit_houses=th,
    )
    assert ctx.current_transits is not None
    assert ctx.current_transits.target_datetime.tzinfo is not None
    assert (
        ctx.current_transits.target_datetime.utcoffset().total_seconds() == 0
    )


def test_context_is_json_serializable():
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata",
        d1=make_sample_d1(),
        active_dasha=make_sample_active_dasha(),
        transit_houses=make_sample_transit_houses(),
    )
    dumped = ctx.model_dump(mode="json")
    assert dumped["calculation_metadata"]["ayanamsa"] == "LAHIRI"
    assert dumped["current_transits"]["reports"][0]["graha"] == "SATURN"
    assert dumped["current_dasha"]["mahadasha"]["lord"] == "JUPITER"

def test_build_includes_shadbala_in_data_used(sample_d1):
    """A fetched shadbala must appear in data_used and in the context."""
    from app.schemas.shadbala import ShadbalaPlanetResponse, ShadbalaResponse

    shadbala = ShadbalaResponse(
        profile_id="prof_test",
        planets={
            "SUN": ShadbalaPlanetResponse(
                sthana_bala=1.0, dig_bala=2.0, kala_bala=3.0,
                cheshta_bala=4.0, naisargika_bala=5.0, drik_bala=6.0,
                total_rupas=21.0,
            ),
        },
    )
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata",
        d1=sample_d1,
        shadbala=shadbala,
    )
    assert "SHADBALA" in ctx.data_used
    assert ctx.planetary_analysis is not None
    assert ctx.planetary_analysis.shadbala is not None
    assert "SUN" in ctx.planetary_analysis.shadbala.planets
    assert ctx.planetary_analysis.shadbala.planets["SUN"]["total_rupas"] == 21.0

def test_build_includes_yogas_in_extras(sample_d1):
    from app.schemas.yogas import YogasResponse, YogaResponse
    yogas = YogasResponse(
        profile_id="prof_test",
        total=1,
        yogas=[
            YogaResponse(
                name="Raja Yoga", category="raja",
                planets=["JUPITER", "SUN"], strength="strong",
                description="Guru-Chandra yoga.",
            ),
        ],
    )
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata", d1=sample_d1, yogas=yogas
    )
    assert "YOGAS" in ctx.data_used
    assert "yogas" in ctx.extras
    assert ctx.extras["yogas"]["total"] == 1
    assert ctx.extras["yogas"]["items"][0]["name"] == "Raja Yoga"


def test_build_includes_doshas_in_extras(sample_d1):
    from app.schemas.doshas import DoshasResponse, DoshaResponse
    doshas = DoshasResponse(
        profile_id="prof_test",
        total=1,
        doshas=[
            DoshaResponse(
                name="Manglik", severity="mild",
                planets=["MARS"], houses=[1, 4, 7, 8],
                description="Manglik dosha.",
            ),
        ],
    )
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata", d1=sample_d1, doshas=doshas
    )
    assert "DOSHAS" in ctx.data_used
    assert ctx.extras["doshas"]["total"] == 1


def test_build_includes_panchanga_in_extras(sample_d1):
    from app.schemas.panchanga import (
        PanchangaResponse, TithiResponse, NakshatraResponse,
        YogaResponse as PanchangaYogaResponse, KaranaResponse, VaraResponse,
    )
    panchanga = PanchangaResponse(
        profile_id="prof_test",
        datetime="2026-12-12T09:00:00+00:00",
        tithi=TithiResponse(tithi_number=5, tithi_name="Panchami",
                            paksha="Shukla", fraction_elapsed=0.5),
        nakshatra=NakshatraResponse(nakshatra_index=3, nakshatra_name="Rohini",
                                    pada=2, lord="Moon"),
        yoga=PanchangaYogaResponse(yoga_number=10, yoga_name="Sukarma",
                                    fraction_elapsed=0.3),
        karana=KaranaResponse(karana_number=1, karana_name="Bava",
                              is_movable=True),
        vara=VaraResponse(vara_number=3, vara_name="Wednesday",
                          ruling_planet="Mercury"),
    )
    ctx = ContextBuilder().build(
        profile_timezone="Asia/Kolkata", d1=sample_d1, panchanga=panchanga
    )
    assert "PANCHANGA" in ctx.data_used
    assert ctx.extras["panchanga"]["tithi"] == "Panchami"
    assert ctx.extras["panchanga"]["nakshatra"] == "Rohini"