"""D12 Dwadashamsha chart — twelve-fold division.

Each 30° sign is divided into twelve 2°30' (2.5°) segments. Unlike
most other divisional charts, D12 uses a uniform rule: segment 1
maps to the source sign, segment 2 to the next sign, and so on.
There is no odd/even or modality-dependent starting sign.

Formula: divisional_sign = (source_sign + segment - 1) % 12
where segment is 1 through 12.

The D12 chart is used for parental legacy and ancestry.
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D12_DIVISION = 12

# Segment width: 30° / 12 = 2.5°
D12_SEGMENT_WIDTH = 2.5


def longitude_to_d12_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D12 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-11), using integer arithmetic
    segment_0based = int(sign.degree_in_sign / D12_SEGMENT_WIDTH)

    # Guard against floating-point edge cases
    if segment_0based >= D12_DIVISION:
        segment_0based = D12_DIVISION - 1

    return (sign.sign_index + segment_0based) % 12


def build_d12_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D12 Dwadashamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D12", division=12.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d12_sign = longitude_to_d12_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d12_sign,
            divisional_sign_name=SIGN_NAMES[d12_sign],
        )
        sign_planets[d12_sign].append(graha)

    asc_d12_sign = longitude_to_d12_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D12",
        division=12,
        ascendant_sign_index=asc_d12_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d12_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )