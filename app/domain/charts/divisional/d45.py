"""D45 Akshavedamsha chart — forty-five-fold division.

Each 30° sign is divided into forty-five 0°40' (0.6667°) segments.
The starting sign depends on the source sign's modality:

- Movable signs (Aries, Cancer, Libra, Capricorn): start from Aries (0).
- Fixed signs (Taurus, Leo, Scorpio, Aquarius): start from Leo (4).
- Dual signs (Gemini, Virgo, Sagittarius, Pisces): start from
  Sagittarius (8).

Modality classification via index % 3:
    0 -> movable, 1 -> fixed, 2 -> dual

Formula: divisional_sign = (start_sign + segment - 1) % 12
where segment is 1 through 45.

The D45 chart is used for paternal legacy and character (pitru sukha).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D45_DIVISION = 45

# Segment width: 30° / 45 = 0.6667°
D45_SEGMENT_WIDTH = 30.0 / 45.0


# Absolute start signs for D45 based on modality
START_SIGNS = {
    0: 0,   # movable -> Aries
    1: 4,   # fixed -> Leo
    2: 8,   # dual -> Sagittarius
}


def _modality(sign_index: int) -> int:
    """Return modality: 0 = movable, 1 = fixed, 2 = dual."""
    return sign_index % 3


def longitude_to_d45_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D45 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-44), using integer arithmetic
    segment_0based = int(sign.degree_in_sign * D45_DIVISION / 30.0)

    # Guard against floating-point edge cases
    if segment_0based >= D45_DIVISION:
        segment_0based = D45_DIVISION - 1

    modality = _modality(sign.sign_index)
    start_sign = START_SIGNS[modality]
    return (start_sign + segment_0based) % 12


def build_d45_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D45 Akshavedamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D45", division=45.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d45_sign = longitude_to_d45_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d45_sign,
            divisional_sign_name=SIGN_NAMES[d45_sign],
        )
        sign_planets[d45_sign].append(graha)

    asc_d45_sign = longitude_to_d45_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D45",
        division=45,
        ascendant_sign_index=asc_d45_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d45_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )