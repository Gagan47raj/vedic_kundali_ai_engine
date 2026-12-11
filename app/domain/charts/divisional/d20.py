"""D20 Vimshamsha chart — twenty-fold division.

Each 30° sign is divided into twenty 1°30' (1.5°) segments. The
starting sign for the D20 sequence depends on the source sign's
modality:

- Movable signs (Aries, Cancer, Libra, Capricorn): start from Aries (0).
- Fixed signs (Taurus, Leo, Scorpio, Aquarius): start from
  Sagittarius (8).
- Dual signs (Gemini, Virgo, Sagittarius, Pisces): start from Leo (4).

IMPORTANT: The fixed and dual start signs are SWAPPED compared to D16.
D16 uses fixed->Leo, dual->Sagittarius. D20 uses fixed->Sagittarius,
dual->Leo. This is a known source of confusion and must be verified
against classical references.

Formula: divisional_sign = (start_sign + segment - 1) % 12
where segment is 1 through 20.

The D20 chart is used for spiritual progress, religious devotion,
and upasana (worship).
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Number of segments
D20_DIVISION = 20

# Segment width: 30° / 20 = 1.5°
D20_SEGMENT_WIDTH = 1.5


# Absolute start signs for D20 based on modality
# NOTE: fixed and dual are swapped compared to D16
START_SIGNS = {
    0: 0,   # movable -> Aries
    1: 8,   # fixed -> Sagittarius
    2: 4,   # dual -> Leo
}


def _modality(sign_index: int) -> int:
    """Return modality: 0 = movable, 1 = fixed, 2 = dual."""
    return sign_index % 3


def longitude_to_d20_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D20 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)

    # Segment index (0-19), using integer arithmetic
    segment_0based = int(sign.degree_in_sign / D20_SEGMENT_WIDTH)

    # Guard against floating-point edge cases
    if segment_0based >= D20_DIVISION:
        segment_0based = D20_DIVISION - 1

    modality = _modality(sign.sign_index)
    start_sign = START_SIGNS[modality]
    return (start_sign + segment_0based) % 12


def build_d20_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D20 Vimshamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D20", division=20.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d20_sign = longitude_to_d20_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d20_sign,
            divisional_sign_name=SIGN_NAMES[d20_sign],
        )
        sign_planets[d20_sign].append(graha)

    asc_d20_sign = longitude_to_d20_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D20",
        division=20,
        ascendant_sign_index=asc_d20_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d20_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )