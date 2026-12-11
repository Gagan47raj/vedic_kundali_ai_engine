"""D24 Chaturvimshamsha chart — twenty-four-fold division.

Each 30° sign is divided into twenty-four 1°15' (1.25°) segments.
The starting sign depends on the source sign's odd/even nature:

- Odd signs (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius):
  start from Leo (4).
- Even signs (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces):
  start from Cancer (3).

Formula: divisional_sign = (start_sign + segment - 1) % 12
where segment is 1 through 24.

Odd/even classification uses index % 2:
    index % 2 == 0 -> odd sign
    index % 2 == 1 -> even sign

The D24 chart is used for education, learning, and academic
achievements (vidya).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D24_DIVISION = 24

# Segment width: 30° / 24 = 1.25°
D24_SEGMENT_WIDTH = 1.25


# Absolute start signs for D24 based on odd/even
START_SIGNS = {
    0: 4,   # odd -> Leo
    1: 3,   # even -> Cancer
}


def longitude_to_d24_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D24 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-23), using integer arithmetic
    segment_0based = int(sign.degree_in_sign / D24_SEGMENT_WIDTH)

    # Guard against floating-point edge cases
    if segment_0based >= D24_DIVISION:
        segment_0based = D24_DIVISION - 1

    # Odd/even via index % 2
    is_odd_sign = (sign.sign_index % 2) == 0
    start_sign = START_SIGNS[0] if is_odd_sign else START_SIGNS[1]

    return (start_sign + segment_0based) % 12


def build_d24_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D24 Chaturvimshamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D24", division=24.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d24_sign = longitude_to_d24_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d24_sign,
            divisional_sign_name=SIGN_NAMES[d24_sign],
        )
        sign_planets[d24_sign].append(graha)

    asc_d24_sign = longitude_to_d24_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D24",
        division=24,
        ascendant_sign_index=asc_d24_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d24_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )