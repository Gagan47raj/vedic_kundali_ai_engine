"""D3 Drekkana chart — three-fold division.

Each 30° sign is divided into three 10° segments. Parashari rules:
- First 10° (0°–10°): same sign (1st from source)
- Second 10° (10°–20°): 5th from source
- Third 10° (20°–30°): 9th from source

Formula: divisional_sign = (source_sign_index + (segment - 1) * 4) % 12
where segment is 1, 2, or 3.

The D3 chart is used for sibling analysis and courage (parakrama).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Segment width: 30° / 3 = 10°
D3_SEGMENT_WIDTH = 10.0


def longitude_to_d3_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D3 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)
    segment = int(sign.degree_in_sign / D3_SEGMENT_WIDTH) + 1  # 1, 2, or 3
    offset = (segment - 1) * 4  # 0, 4, or 8
    return (sign.sign_index + offset) % 12


def build_d3_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D3 Drekkana chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D3", division=3.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d3_sign = longitude_to_d3_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d3_sign,
            divisional_sign_name=SIGN_NAMES[d3_sign],
        )
        sign_planets[d3_sign].append(graha)

    asc_source = longitude_to_sign(ascendant.longitude)
    asc_d3_sign = longitude_to_d3_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D3",
        division=3,
        ascendant_sign_index=asc_d3_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d3_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )