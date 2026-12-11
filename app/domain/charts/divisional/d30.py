"""D30 Trimshamsha chart — thirty-fold division (non-uniform).

IMPORTANT: Unlike D2-D27, D30 does NOT divide each sign into 30 equal
1° segments. The classical Parashari rule divides each sign into FIVE
unequal segments, each ruled by a specific planet.

For ODD signs (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius):
    Segment 1 (0°-5°):   Mars     -> Aries (0)
    Segment 2 (5°-10°):  Saturn   -> Aquarius (10)
    Segment 3 (10°-18°): Jupiter  -> Sagittarius (8)
    Segment 4 (18°-25°): Mercury  -> Gemini (2)
    Segment 5 (25°-30°): Venus    -> Libra (6)

For EVEN signs (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces):
    Segment 1 (0°-5°):   Venus    -> Taurus (1)
    Segment 2 (5°-12°):  Mercury  -> Virgo (5)
    Segment 3 (12°-20°): Jupiter  -> Pisces (11)
    Segment 4 (20°-25°): Saturn   -> Capricorn (9)
    Segment 5 (25°-30°): Mars     -> Scorpio (7)

The D30 chart is used for misfortune, disease, and adversities.
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Division count (semantic — D30 is not 30 equal segments, but named D30)
D30_DIVISION = 30


# Odd sign segments: (upper_bound_exclusive, sign_index)
# The boundaries are 5, 10, 18, 25, 30
ODD_SEGMENTS = (
    (5.0, 0),    # 0-5: Mars -> Aries
    (10.0, 10),  # 5-10: Saturn -> Aquarius
    (18.0, 8),   # 10-18: Jupiter -> Sagittarius
    (25.0, 2),   # 18-25: Mercury -> Gemini
    (30.0, 6),   # 25-30: Venus -> Libra
)

# Even sign segments: (upper_bound_exclusive, sign_index)
# The boundaries are 5, 12, 20, 25, 30
EVEN_SEGMENTS = (
    (5.0, 1),    # 0-5: Venus -> Taurus
    (12.0, 5),   # 5-12: Mercury -> Virgo
    (20.0, 11),  # 12-20: Jupiter -> Pisces
    (25.0, 9),   # 20-25: Saturn -> Capricorn
    (30.0, 7),   # 25-30: Mars -> Scorpio
)


def longitude_to_d30_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D30 sign index.

    Returns a sign index 0-11.
    """
    sign = longitude_to_sign(longitude)
    degree = sign.degree_in_sign

    # Odd/even via index % 2
    is_odd_sign = (sign.sign_index % 2) == 0

    segments = ODD_SEGMENTS if is_odd_sign else EVEN_SEGMENTS
    for upper_bound, sign_index in segments:
        if degree < upper_bound:
            return sign_index

    # Floating-point edge: degree exactly 30.0 should not occur, but
    # if it does, return the last segment's sign.
    return segments[-1][1]


def build_d30_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D30 Trimshamsha chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D30", division=30.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {s: [] for s in range(12)}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d30_sign = longitude_to_d30_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d30_sign,
            divisional_sign_name=SIGN_NAMES[d30_sign],
        )
        sign_planets[d30_sign].append(graha)

    asc_d30_sign = longitude_to_d30_sign(ascendant.longitude)

    return DivisionalChart(
        chart_type="D30",
        division=30,
        ascendant_sign_index=asc_d30_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d30_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
            if planets
        },
    )