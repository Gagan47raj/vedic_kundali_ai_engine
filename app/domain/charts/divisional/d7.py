"""D7 Saptamsha chart — seven-fold division.

Each 30° sign is divided into seven segments of approximately 4.2857°
(4°17'08.57"). Parashari rules:
- Odd signs: segments map to signs starting from the same sign.
- Even signs: segments map to signs starting from the 7th from source.

Formula:
    odd sign:  (source_sign + segment - 1) % 12
    even sign: (source_sign + 6 + segment - 1) % 12
where segment is 1 through 7.

The D7 chart is used for children, progeny, and creative legacy.
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D7_DIVISION = 7


def longitude_to_d7_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D7 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)
    # Segment index (0-6) using integer arithmetic to avoid float issues
    segment_0based = int(sign.degree_in_sign * D7_DIVISION / 30.0)

    # Guard against floating-point edge cases (degree exactly 30.0 should not occur)
    if segment_0based >= D7_DIVISION:
        segment_0based = D7_DIVISION - 1

    # 1-based sign numbering: Aries=1 (odd), Taurus=2 (even), etc.
    is_odd_sign = (sign.sign_index % 2) == 0  # sign_index 0 = Aries = odd

    if is_odd_sign:
        offset = segment_0based
    else:
        offset = 6 + segment_0based

    return (sign.sign_index + offset) % 12


def build_d7_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D7 Saptamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D7", division=7.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d7_sign = longitude_to_d7_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d7_sign,
            divisional_sign_name=SIGN_NAMES[d7_sign],
        )
        sign_planets[d7_sign].append(graha)

    asc_d7_sign = longitude_to_d7_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D7",
        division=7,
        ascendant_sign_index=asc_d7_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d7_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )