"""Dig Bala — directional strength.

Based on the planet's position relative to the four cardinal points:
- Jupiter and Mercury are strongest at the Ascendant (1st house).
- Sun and Mars are strongest at the 10th house (Midheaven).
- Saturn is strongest at the 7th house (Descendant).
- Moon and Venus are strongest at the 4th house (Imum Coeli).

Maximum strength = 1 rupa (60 shashtiamsas) at the strongest point,
0 at the opposite point.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign


# Strongest house for each planet (1-based)
DIG_BALA_STRONGEST_HOUSE: dict[Graha, int] = {
    Graha.JUPITER: 1,
    Graha.MERCURY: 1,
    Graha.SUN: 10,
    Graha.MARS: 10,
    Graha.SATURN: 7,
    Graha.MOON: 4,
    Graha.VENUS: 4,
}


@dataclass(frozen=True)
class DigBalaResult:
    """Dig Bala for one planet.

    planet: the planet.
    dig_bala: directional strength in rupas (0-1).
    strongest_house: the house where this planet is strongest.
    actual_house: the house the planet occupies.
    """
    planet: Graha
    dig_bala: float
    strongest_house: int
    actual_house: int


def compute_dig_bala(
    planet: Graha,
    position: PlanetPosition,
    ascendant_sign_index: int,
) -> DigBalaResult:
    """Compute Dig Bala for a planet.

    Strength is proportional to the angular distance from the
    weakest point (opposite the strongest house). At the strongest
    house, dig_bala = 1.0 rupa. At the opposite house, dig_bala = 0.
    """
    from app.domain.charts.d1 import house_for_sign

    sign = longitude_to_sign(position.longitude)
    actual_house = house_for_sign(sign.sign_index, ascendant_sign_index)
    strongest_house = DIG_BALA_STRONGEST_HOUSE[planet]

    # Angular distance from strongest house (0-6 houses)
    distance = abs(actual_house - strongest_house)
    if distance > 6:
        distance = 12 - distance

    # Linear ramp: 0 at opposite, 1 at strongest
    dig_bala = 1.0 - (distance / 6.0)

    return DigBalaResult(
        planet=planet,
        dig_bala=dig_bala,
        strongest_house=strongest_house,
        actual_house=actual_house,
    )