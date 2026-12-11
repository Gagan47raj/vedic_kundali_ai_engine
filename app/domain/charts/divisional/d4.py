"""D4 Chaturthamsha chart — four-fold division.

Each 30° sign is divided into four 7°30' segments. Parashari rules:
- First 7°30' (0°–7.5°): same sign (1st from source)
- Second 7°30' (7.5°–15°): 4th from source
- Third 7°30' (15°–22.5°): 7th from source
- Fourth 7°30' (22.5°–30°): 10th from source

Formula: divisional_sign = (source_sign_index + (segment - 1) * 3) % 12
where segment is 1, 2, 3, or 4.

The D4 chart is used for property, assets, and material well-being
(sukha).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Segment width: 30° / 4 = 7.5°
D4_SEGMENT_WIDTH = 7.5


def longitude_to_d4_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D4 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)
    segment = int(sign.degree_in_sign / D4_SEGMENT_WIDTH) + 1  # 1, 2, 3, or 4
    offset = (segment - 1) * 3  # 0, 3, 6, or 9
    return (sign.sign_index + offset) % 12


def build_d4_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D4 Chaturthamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D4", division=4.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d4_sign = longitude_to_d4_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d4_sign,
            divisional_sign_name=SIGN_NAMES[d4_sign],
        )
        sign_planets[d4_sign].append(graha)

    asc_d4_sign = longitude_to_d4_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D4",
        division=4,
        ascendant_sign_index=asc_d4_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d4_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )