"""D27 Saptavimshamsha (Bhamsha) chart — twenty-seven-fold division.

Each 30° sign is divided into twenty-seven 1°06'40" (1.1111°) segments.
The starting sign depends on the source sign's element:

- Fire signs (Aries, Leo, Sagittarius): start from Aries (0).
- Earth signs (Taurus, Virgo, Capricorn): start from Cancer (3).
- Air signs (Gemini, Libra, Aquarius): start from Libra (6).
- Water signs (Cancer, Scorpio, Pisces): start from Capricorn (9).

Element classification via index % 4:
    0 -> fire, 1 -> earth, 2 -> air, 3 -> water

Formula: divisional_sign = (start_sign + segment - 1) % 12
where segment is 1 through 27.

The D27 chart is used for strength and vitality (bala).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D27_DIVISION = 27

# Segment width: 30° / 27 = 1.1111...°
D27_SEGMENT_WIDTH = 30.0 / 27.0


# Absolute start signs for D27 based on element
START_SIGNS = {
    0: 0,   # fire -> Aries
    1: 3,   # earth -> Cancer
    2: 6,   # air -> Libra
    3: 9,   # water -> Capricorn
}


def _element(sign_index: int) -> int:
    """Return element: 0 = fire, 1 = earth, 2 = air, 3 = water."""
    return sign_index % 4


def longitude_to_d27_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D27 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-26), using integer arithmetic
    segment_0based = int(sign.degree_in_sign * D27_DIVISION / 30.0)

    # Guard against floating-point edge cases
    if segment_0based >= D27_DIVISION:
        segment_0based = D27_DIVISION - 1

    element = _element(sign.sign_index)
    start_sign = START_SIGNS[element]
    return (start_sign + segment_0based) % 12


def build_d27_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D27 Saptavimshamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D27", division=27.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d27_sign = longitude_to_d27_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d27_sign,
            divisional_sign_name=SIGN_NAMES[d27_sign],
        )
        sign_planets[d27_sign].append(graha)

    asc_d27_sign = longitude_to_d27_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D27",
        division=27,
        ascendant_sign_index=asc_d27_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d27_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )