"""D60 Shashtiamsha chart — sixty-fold division.

Each 30° sign is divided into sixty 0°30' (0.5°) segments. The
starting sign depends on the source sign's odd/even nature:

- Odd signs (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius):
  start from the same sign (1st from source).
- Even signs (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces):
  start from the 7th sign from source.

Formula:
    odd sign:  (source_sign + segment - 1) % 12
    even sign: (source_sign + 6 + segment - 1) % 12
where segment is 1 through 60.

Odd/even classification uses index % 2:
    index % 2 == 0 -> odd sign
    index % 2 == 1 -> even sign

The D60 chart is used for overall karma and fine-grained life
outcomes. It is the most granular divisional chart and is considered
second only to D1 and D9 in importance.
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D60_DIVISION = 60

# Segment width: 30° / 60 = 0.5°
D60_SEGMENT_WIDTH = 0.5


def longitude_to_d60_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D60 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-59), using integer arithmetic
    segment_0based = int(sign.degree_in_sign / D60_SEGMENT_WIDTH)

    # Guard against floating-point edge cases
    if segment_0based >= D60_DIVISION:
        segment_0based = D60_DIVISION - 1

    # Odd/even via index % 2
    is_odd_sign = (sign.sign_index % 2) == 0

    if is_odd_sign:
        offset = segment_0based
    else:
        offset = 6 + segment_0based

    return (sign.sign_index + offset) % 12


def build_d60_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D60 Shashtiamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D60", division=60.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d60_sign = longitude_to_d60_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d60_sign,
            divisional_sign_name=SIGN_NAMES[d60_sign],
        )
        sign_planets[d60_sign].append(graha)

    asc_d60_sign = longitude_to_d60_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D60",
        division=60,
        ascendant_sign_index=asc_d60_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d60_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )