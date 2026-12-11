"""Drik Bala — aspectual strength.

Based on aspects received by a planet from other planets.
Benefic aspects increase strength; malefic aspects decrease it.

Simplified implementation: uses only the 7th-house aspect.
Full classical formula uses all Parashari aspects.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition


# Benefic planets for Drik Bala
BENEFICS: frozenset[Graha] = frozenset({Graha.JUPITER, Graha.VENUS, Graha.MERCURY})
# Malefic planets for Drik Bala
MALEFICS: frozenset[Graha] = frozenset({Graha.SUN, Graha.MARS, Graha.SATURN})


@dataclass(frozen=True)
class DrikBalaResult:
    """Drik Bala for one planet.

    planet: the planet.
    drik_bala: aspectual strength in rupas (0-1).
    benefic_count: number of benefic aspects received.
    malefic_count: number of malefic aspects received.
    """
    planet: Graha
    drik_bala: float
    benefic_count: int
    malefic_count: int


def compute_drik_bala(
    planet: Graha,
    positions: dict[Graha, "PlanetPosition"],
    ascendant_sign_index: int,
) -> DrikBalaResult:
    """Compute Drik Bala for a planet.

    Simplified: counts benefic and malefic aspects from other planets.
    Each benefic aspect adds 0.1 rupa; each malefic aspect subtracts 0.1.
    Minimum 0.0, maximum 1.0.
    """
    from app.domain.charts.d1 import house_for_sign
    from app.domain.veda.sign import longitude_to_sign

    target_sign = longitude_to_sign(positions[planet].longitude).sign_index
    target_house = house_for_sign(target_sign, ascendant_sign_index)

    benefic_count = 0
    malefic_count = 0

    for other, pos in positions.items():
        if other == planet:
            continue
        other_sign = longitude_to_sign(pos.longitude).sign_index
        other_house = house_for_sign(other_sign, ascendant_sign_index)
        # 7th aspect: target is 6 houses ahead
        if (other_house + 6) % 12 + 1 == target_house:
            if other in BENEFICS:
                benefic_count += 1
            elif other in MALEFICS:
                malefic_count += 1

    bala = max(0.0, min(1.0, 0.5 + 0.1 * benefic_count - 0.1 * malefic_count))

    return DrikBalaResult(
        planet=planet,
        drik_bala=bala,
        benefic_count=benefic_count,
        malefic_count=malefic_count,
    )