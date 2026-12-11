"""Kaal Sarp Dosha — all planets between Rahu and Ketu.

All seven planets (excluding nodes) are hemmed between Rahu and
Ketu on one side of the zodiac.
"""

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.doshas.types import DoshaResult


SEVEN_PLANETS: tuple[Graha, ...] = (
    Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
    Graha.JUPITER, Graha.VENUS, Graha.SATURN,
)


def detect_kaal_sarp_dosha(
    natal_positions: dict[Graha, PlanetPosition],
) -> list[DoshaResult]:
    """Detect Kaal Sarp Dosha.

    All seven planets are between Rahu and Ketu in one direction.
    """
    rahu_lon = natal_positions[Graha.RAHU].longitude
    ketu_lon = natal_positions[Graha.KETU].longitude

    # Determine the two arcs: from Rahu to Ketu (direct) and
    # from Ketu to Rahu (direct)
    # arc1: rahu -> ketu (mod 360)
    arc1_length = (ketu_lon - rahu_lon) % 360.0
    arc2_length = 360.0 - arc1_length

    # Check which arc all seven planets fall into
    all_in_arc1 = True
    all_in_arc2 = True

    for planet in SEVEN_PLANETS:
        pos = natal_positions[planet].longitude
        # Distance from Rahu in direct order
        dist_from_rahu = (pos - rahu_lon) % 360.0
        if dist_from_rahu > arc1_length:
            all_in_arc1 = False
        if dist_from_rahu < arc1_length:
            all_in_arc2 = False

    if all_in_arc1 or all_in_arc2:
        return [DoshaResult(
            name="Kaal Sarp Dosha",
            severity="Strong",
            planets=tuple(SEVEN_PLANETS),
            houses=(),
            description=(
                "All seven planets are hemmed between Rahu and Ketu"
            ),
        )]

    return []