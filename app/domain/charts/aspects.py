"""Vedic planetary aspects (drishti).

Aspects are house-based in classical Parashari astrology. Every planet
aspects its 7th house. Mars, Jupiter, Saturn, Rahu, and Ketu have
special extra aspects.

This module produces a flat list of Aspect objects. Each aspect is
directional: "Jupiter in House 10 aspects House 4" is a separate fact
from "Mercury in House 4 aspects House 10".

Aspect strength and benefic/malefic classification are NOT computed
here. Those belong to Phase 8.
"""

from app.domain.charts.types import Aspect, D1Chart
from app.domain.ephemeris.types import Graha


# Aspect rules: planet -> tuple of offset house increments (0-based).
# An offset of 0 means the planet's own house (not used; no self-aspect).
# Offset of 1 = 2nd house, ..., offset of 11 = 12th house.
# The 7th aspect is offset 6. The 4th aspect is offset 3. The 5th is 4.
# The 3rd is 2. The 8th is 7. The 9th is 8. The 10th is 9.
ASPECT_RULES: dict[Graha, tuple[int, ...]] = {
    Graha.SUN: (6,),           # 7th only
    Graha.MOON: (6,),          # 7th only
    Graha.MERCURY: (6,),       # 7th only
    Graha.VENUS: (6,),         # 7th only
    Graha.MARS: (3, 6, 7),     # 4th, 7th, 8th
    Graha.JUPITER: (4, 6, 8),  # 5th, 7th, 9th
    Graha.SATURN: (2, 6, 9),   # 3rd, 7th, 10th
    Graha.RAHU: (4, 6, 8),     # 5th, 7th, 9th (Jupiter-like)
    Graha.KETU: (4, 6, 8),     # 5th, 7th, 9th (Jupiter-like)
}


def _ordinal_from_offset(offset: int) -> str:
    """Convert a 0-based offset to an ordinal string: 6 -> '7th'."""
    n = offset + 1
    if n == 1:
        return "1st"
    if n == 2:
        return "2nd"
    if n == 3:
        return "3rd"
    return f"{n}th"


def _aspected_house(planet_house: int, offset: int) -> int:
    """Return the house number aspected by a planet at planet_house.

    Uses modulo 12 to wrap around: House 10 + 6 = House 4.
    planet_house is 1-based; the formula converts to 0-based,
    adds the offset, takes modulo 12, then converts back to 1-based.
    """
    return ((planet_house - 1 + offset) % 12) + 1


def compute_aspects(chart: D1Chart) -> tuple[Aspect, ...]:
    """Return all Vedic aspects in the chart.

    Iterates over all nine grahas in the chart, applies each one's
    aspect rule, and produces a flat tuple of Aspect objects.

    The order is deterministic: planets in Graha enum order, then
    their aspects in offset order as declared in ASPECT_RULES.
    """
    aspects: list[Aspect] = []
    for graha in Graha:
        planet = chart.planets[graha]
        offsets = ASPECT_RULES[graha]
        for offset in offsets:
            target_house = _aspected_house(planet.house_number, offset)
            target_info = chart.houses[target_house]
            aspects.append(
                Aspect(
                    aspecting_planet=graha,
                    aspect_type=_ordinal_from_offset(offset),
                    aspected_house=target_house,
                    aspected_sign_index=target_info.sign_index,
                    aspected_sign_name=target_info.sign_name,
                    aspected_planets=target_info.planets,
                )
            )
    return tuple(aspects)