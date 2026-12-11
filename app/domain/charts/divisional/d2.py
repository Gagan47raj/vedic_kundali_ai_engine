"""D2 Hora chart — two-fold division.

Each 30° sign is divided into two 15° halves. Parashari rules:
- Odd signs (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius):
  first half -> Leo (Sun's hora), second half -> Cancer (Moon's hora)
- Even signs (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces):
  first half -> Cancer (Moon's hora), second half -> Leo (Sun's hora)

Only Cancer and Leo appear in a D2 chart. All planets and the
Ascendant map to one of these two signs.

The D2 chart is used for wealth analysis in classical Vedic astrology.
"""

from app.domain.charts.divisional.types import (
    DivisionalChart,
    DivisionalPlacement,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


# Cancer (3) is Moon's hora, Leo (4) is Sun's hora
MOON_HORA_SIGN = 3   # Cancer
SUN_HORA_SIGN = 4    # Leo


def longitude_to_d2_sign(longitude: float) -> int:
    """Map a sidereal longitude to its D2 sign index.

    Returns 3 (Cancer) or 4 (Leo).
    """
    sign = longitude_to_sign(longitude)
    is_odd_sign = (sign.sign_index % 2) == 0  # Aries=0 is odd in 1-based counting
    # In 1-based sign numbering: Aries=1 (odd), Taurus=2 (even), etc.
    # sign_index 0 = Aries = odd sign
    is_odd_sign_1based = (sign.sign_index + 1) % 2 == 1

    in_first_half = sign.degree_in_sign < 15.0

    if is_odd_sign_1based:
        # Odd sign: first half -> Leo, second half -> Cancer
        return SUN_HORA_SIGN if in_first_half else MOON_HORA_SIGN
    else:
        # Even sign: first half -> Cancer, second half -> Leo
        return MOON_HORA_SIGN if in_first_half else SUN_HORA_SIGN


def build_d2_chart(
    ascendant: AscendantResult,
    positions: dict[Graha, PlanetPosition],
) -> DivisionalChart:
    """Build the D2 Hora chart.

    Args:
        ascendant: AscendantResult from Phase 3.7.
        positions: dict of nine grahas from Phase 3.5.

    Returns:
        DivisionalChart with chart_type="D2", division=2.
    """
    placements: dict[Graha, DivisionalPlacement] = {}
    sign_planets: dict[int, list[Graha]] = {MOON_HORA_SIGN: [], SUN_HORA_SIGN: []}

    for graha, pos in positions.items():
        source_sign = longitude_to_sign(pos.longitude)
        d2_sign = longitude_to_d2_sign(pos.longitude)
        placements[graha] = DivisionalPlacement(
            graha=graha,
            source_longitude=pos.longitude,
            source_sign_index=source_sign.sign_index,
            source_degree=source_sign.degree_in_sign,
            divisional_sign_index=d2_sign,
            divisional_sign_name=SIGN_NAMES[d2_sign],
        )
        sign_planets[d2_sign].append(graha)

    asc_source = longitude_to_sign(ascendant.longitude)
    asc_d2_sign = longitude_to_d2_sign(ascendant.longitude)
    if asc_d2_sign not in sign_planets:
        sign_planets[asc_d2_sign] = []

    return DivisionalChart(
        chart_type="D2",
        division=2,
        ascendant_sign_index=asc_d2_sign,
        ascendant_sign_name=SIGN_NAMES[asc_d2_sign],
        placements=placements,
        sign_planets={
            s: tuple(sorted(planets, key=lambda g: g.value))
            for s, planets in sign_planets.items()
        },
    )