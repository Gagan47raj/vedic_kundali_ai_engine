"""D9 Navamsa chart — nine-fold division.

Each 30° sign is divided into nine 3°20' (3.3333°) segments. The
starting sign for the Navamsa sequence depends on the source sign's
modality (movable, fixed, or dual), per Brihat Parashara Hora Shastra,
Chapter 6:

- Movable signs (Aries, Cancer, Libra, Capricorn): start from the
  same sign.
- Fixed signs (Taurus, Leo, Scorpio, Aquarius): start from the 9th
  sign from the source (offset +8).
- Dual signs (Gemini, Virgo, Sagittarius, Pisces): start from the 5th
  sign from the source (offset +4).

Formula: divisional_sign = (start_sign + (segment - 1)) % 12
where segment is 1 through 9.

Modality is determined arithmetically via index % 3:
    0 -> movable, 1 -> fixed, 2 -> dual

This avoids a hand-maintained table and the class of error that can
occur in manual classification.

The D9 chart is used for marriage compatibility, dharma, and the
Navamsa lagna (D9 Ascendant).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D9_DIVISION = 9

# Segment width: 30° / 9 = 3.3333...°
D9_SEGMENT_WIDTH = 30.0 / 9.0


# Modality offsets (0-based sign index arithmetic)
MODALITY_OFFSET = {
    0: 0,   # movable: start from same sign
    1: 8,   # fixed: 9th from source (8 signs forward)
    2: 4,   # dual: 5th from source (4 signs forward)
}


def _modality(sign_index: int) -> int:
    """Return modality: 0 = movable, 1 = fixed, 2 = dual.

    Uses index % 3 arithmetic, not a hand-maintained table.
    """
    return sign_index % 3


def longitude_to_d9_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D9 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-8), using integer arithmetic to avoid float issues
    segment_0based = int(sign.degree_in_sign * D9_DIVISION / 30.0)

    # Guard against floating-point edge cases
    if segment_0based >= D9_DIVISION:
        segment_0based = D9_DIVISION - 1

    modality = _modality(sign.sign_index)
    start_sign = (sign.sign_index + MODALITY_OFFSET[modality]) % 12
    return (start_sign + segment_0based) % 12


def build_d9_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D9 Navamsa chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D9", division=9.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d9_sign = longitude_to_d9_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d9_sign,
            divisional_sign_name=SIGN_NAMES[d9_sign],
        )
        sign_planets[d9_sign].append(graha)

    asc_d9_sign = longitude_to_d9_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D9",
        division=9,
        ascendant_sign_index=asc_d9_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d9_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )