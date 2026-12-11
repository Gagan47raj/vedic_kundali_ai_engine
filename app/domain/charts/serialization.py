"""Convert D1Chart domain objects to API response schemas.

This is the boundary between the domain layer (frozen dataclasses)
and the API layer (Pydantic models). The domain never imports
Pydantic; this module imports both.
"""

from app.domain.charts.types import D1Chart
from app.domain.conventions.config import AstrologyConfig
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


def chart_to_response(
    chart: D1Chart,
    profile_id: str,
    config: AstrologyConfig,
) -> D1ChartResponse:
    """Serialize a D1Chart to the API response schema.

    Args:
        chart: the domain D1Chart.
        profile_id: the profile identifier this chart belongs to.
        config: the conventions used to calculate the chart.
    """
    planets = {
        graha.name: PlanetInfo(
            graha=graha.name,
            longitude=p.longitude,
            sign_index=p.sign_index,
            sign_name=p.sign_name,
            degree_in_sign=p.degree_in_sign,
            house_number=p.house_number,
            nakshatra_name=p.nakshatra_name,
            pada=p.pada,
            is_retrograde=p.is_retrograde,
            dignity=DignityInfo(
                states=list(p.dignity.states),
                primary=p.dignity.primary,
                is_exalted=p.dignity.is_exalted,
                is_debilitated=p.dignity.is_debilitated,
                is_own_sign=p.dignity.is_own_sign,
                is_mool_trikona=p.dignity.is_mool_trikona,
                exaltation_strength=p.dignity.exaltation_strength,
            ),
            combustion=CombustionInfo(
                is_combust=p.combustion.is_combust,
                separation=p.combustion.separation,
                orb=p.combustion.orb,
                reason=p.combustion.reason,
            ),
        )
        for graha, p in chart.planets.items()
    }

    houses = {
        h: HouseInfoResponse(
            house_number=info.house_number,
            sign_index=info.sign_index,
            sign_name=info.sign_name,
            house_lord=info.house_lord,
            planets=[g.name for g in info.planets],
        )
        for h, info in chart.houses.items()
    }

    signs = {
        s: SignInfoResponse(
            sign_index=info.sign_index,
            sign_name=info.sign_name,
            planets=[g.name for g in info.planets],
        )
        for s, info in chart.signs.items()
    }

    conjunctions = [
        ConjunctionInfo(
            sign_index=c.sign_index,
            sign_name=c.sign_name,
            house_number=c.house_number,
            planets=[g.name for g in c.planets],
            is_stellium=c.is_stellium,
        )
        for c in chart.conjunctions
    ]

    aspects = [
        AspectInfo(
            aspecting_planet=a.aspecting_planet.name,
            aspect_type=a.aspect_type,
            aspected_house=a.aspected_house,
            aspected_sign_index=a.aspected_sign_index,
            aspected_sign_name=a.aspected_sign_name,
            aspected_planets=[g.name for g in a.aspected_planets],
        )
        for a in chart.aspects
    ]

    return D1ChartResponse(
        profile_id=profile_id,
        ascendant=AscendantInfoResponse(
            longitude=chart.ascendant.longitude,
            sign_index=chart.ascendant.sign_index,
            sign_name=chart.ascendant.sign_name,
            degree_in_sign=chart.ascendant.degree_in_sign,
        ),
        conventions_used=ConventionsUsed(
            ayanamsa="LAHIRI",
            node_type=config.node_type.value,
            house_system="WHOLE_SIGN",
            zodiac="SIDEREAL",
        ),
        planets=planets,
        houses=houses,
        signs=signs,
        conjunctions=conjunctions,
        aspects=aspects,
    )