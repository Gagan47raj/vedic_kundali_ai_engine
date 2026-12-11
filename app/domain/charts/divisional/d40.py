"""D40 Khavedamsha chart — forty-fold division.

Each 30° sign is divided into forty 0°45' (0.75°) segments. The
starting sign depends on the source sign's odd/even nature:

- Odd signs (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius):
  start from Aries (0).
- Even signs (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces):
  start from Libra (6).

Formula: divisional_sign = (start_sign + segment - 1) % 12
where segment is 1 through 40.

Odd/even classification uses index % 2:
    index % 2 == 0 -> odd sign
    index % 2 == 1 -> even sign

The D40 chart is used for maternal legacy and auspiciousness
(matru sukha).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D40_DIVISION = 40

# Segment width: 30° / 40 = 0.75°
D40_SEGMENT_WIDTH = 0.75


# Absolute start signs for D40 based on odd/even
START_SIGNS = {
    0: 0,   # odd -> Aries
    1: 6,   # even -> Libra
}


def longitude_to_d40_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D40 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-39), using integer arithmetic
    segment_0based = int(sign.degree_in_sign / D40_SEGMENT_WIDTH)

    # Guard against floating-point edge cases
    if segment_0based >= D40_DIVISION:
        segment_0based = D40_DIVISION - 1

    # Odd/even via index % 2
    is_odd_sign = (sign.sign_index % 2) == 0
    start_sign = START_SIGNS[0] if is_odd_sign else START_SIGNS[1]

    return (start_sign + segment_0based) % 12


def build_d40_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D40 Khavedamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D40", division=40.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d40_sign = longitude_to_d40_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d40_sign,
            divisional_sign_name=SIGN_NAMES[d40_sign],
        )
        sign_planets[d40_sign].append(graha)

    asc_d40_sign = longitude_to_d40_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D40",
        division=40,
        ascendant_sign_index=asc_d40_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d40_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )