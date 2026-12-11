"""D10 Dashamsa chart — ten-fold division.

Each 30° sign is divided into ten 3° segments. Parashari rules:
- Odd signs (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius):
  segments map to signs starting from the same sign.
- Even signs (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces):
  segments map to signs starting from the 9th sign from source.

Formula:
    odd sign:  (source_sign + segment - 1) % 12
    even sign: (source_sign + 8 + segment - 1) % 12
where segment is 1 through 10.

Odd/even classification uses index % 2:
    index % 2 == 0 -> odd sign (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius)
    index % 2 == 1 -> even sign (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces)

The D10 chart is used for career, profession, and public standing.
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D10_DIVISION = 10

# Segment width: 30° / 10 = 3°
D10_SEGMENT_WIDTH = 3.0


def longitude_to_d10_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D10 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-9), using integer arithmetic
    segment_0based = int(sign.degree_in_sign / D10_SEGMENT_WIDTH)

    # Guard against floating-point edge cases
    if segment_0based >= D10_DIVISION:
        segment_0based = D10_DIVISION - 1

    # Odd/even via index % 2
    is_odd_sign = (sign.sign_index % 2) == 0

    if is_odd_sign:
        offset = segment_0based
    else:
        offset = 8 + segment_0based

    return (sign.sign_index + offset) % 12


def build_d10_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D10 Dashamsa chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D10", division=10.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d10_sign = longitude_to_d10_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d10_sign,
            divisional_sign_name=SIGN_NAMES[d10_sign],
        )
        sign_planets[d10_sign].append(graha)

    asc_d10_sign = longitude_to_d10_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D10",
        division=10,
        ascendant_sign_index=asc_d10_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d10_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )