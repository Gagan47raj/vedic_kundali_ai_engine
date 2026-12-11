"""D16 Shodashamsha chart — sixteen-fold division.

Each 30° sign is divided into sixteen 1°52'30" (1.875°) segments.
The starting sign for the D16 sequence depends on the source sign's
modality, but uses ABSOLUTE start signs (not relative to the source):

- Movable signs (Aries, Cancer, Libra, Capricorn): start from Aries (0).
- Fixed signs (Taurus, Leo, Scorpio, Aquarius): start from Leo (4).
- Dual signs (Gemini, Virgo, Sagittarius, Pisces): start from
  Sagittarius (8).

Formula: divisional_sign = (start_sign + segment - 1) % 12
where segment is 1 through 16.

Modality is determined via index % 3:
    0 -> movable, 1 -> fixed, 2 -> dual

The D16 chart is used for vehicles, conveyances, and comforts
(vahana sukha).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D16_DIVISION = 16

# Segment width: 30° / 16 = 1.875°
D16_SEGMENT_WIDTH = 30.0 / 16.0


# Absolute start signs for D16 based on modality
START_SIGNS = {
    0: 0,   # movable -> Aries
    1: 4,   # fixed -> Leo
    2: 8,   # dual -> Sagittarius
}


def _modality(sign_index: int) -> int:
    """Return modality: 0 = movable, 1 = fixed, 2 = dual."""
    return sign_index % 3


def longitude_to_d16_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D16 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-15), using integer arithmetic
    segment_0based = int(sign.degree_in_sign * D16_DIVISION / 30.0)

    # Guard against floating-point edge cases
    if segment_0based >= D16_DIVISION:
        segment_0based = D16_DIVISION - 1

    modality = _modality(sign.sign_index)
    start_sign = START_SIGNS[modality]
    return (start_sign + segment_0based) % 12


def build_d16_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D16 Shodashamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D16", division=16.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d16_sign = longitude_to_d16_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d16_sign,
            divisional_sign_name=SIGN_NAMES[d16_sign],
        )
        sign_planets[d16_sign].append(graha)

    asc_d16_sign = longitude_to_d16_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D16",
        division=16,
        ascendant_sign_index=asc_d16_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d16_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )