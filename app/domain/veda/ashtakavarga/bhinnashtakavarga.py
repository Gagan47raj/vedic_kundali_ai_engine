"""Bhinnashtakavarga (BAV) computation.

For each planet, count how many of the eight reference points
contribute a bindu to each of the twelve signs.

Total bindus per planet's BAV = 48 (validation checksum).
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.ashtakavarga.tables import BINDU_TABLES, REFERENCE_POINTS
from app.domain.veda.sign import longitude_to_sign


@dataclass(frozen=True)
class BhinnashtakavargaResult:
    """Bhinnashtakavarga for one planet.

    planet: the planet whose BAV is computed.
    bindus: tuple of 12 ints, one per sign (index 0 = Aries).
    total: sum of bindus (must be 48).
    """
    planet: Graha
    bindus: tuple[int, ...]
    total: int


def compute_bhinnashtakavarga(
    planet: Graha,
    natal_positions: dict[Graha, "PlanetPosition"],
    ascendant: AscendantResult,
) -> BhinnashtakavargaResult:
    """Compute Bhinnashtakavarga for a planet.

    Args:
        planet: the planet whose BAV is computed.
        natal_positions: dict of Graha -> PlanetPosition for the
            seven planets (Sun through Saturn).
        ascendant: AscendantResult for the Lagna reference.

    Returns:
        BhinnashtakavargaResult with 12 bindu counts and total.
    """
    # Build reference sign indices (0-based)
    ref_signs: dict[str, int] = {}
    for graha, pos in natal_positions.items():
        # Graha.name is uppercase (e.g., "SUN"); REFERENCE_POINTS uses
        # title case (e.g., "Sun"). Normalize before lookup.
        key = graha.name.title()
        if key in REFERENCE_POINTS:
            ref_signs[key] = longitude_to_sign(pos.longitude).sign_index
    ref_signs["Lagna"] = ascendant.sign_index

    # Initialize bindu counts for all 12 signs
    bindus = [0] * 12

    # For each reference point, add a bindu to the signs it contributes to
    tables = BINDU_TABLES[planet]
    for ref_name in REFERENCE_POINTS:
        ref_sign = ref_signs[ref_name]
        houses = tables[ref_name]
        for house in houses:
            # 1-based house from reference -> 0-based sign index
            target_sign = (ref_sign + house - 1) % 12
            bindus[target_sign] += 1

    total = sum(bindus)
    return BhinnashtakavargaResult(
        planet=planet,
        bindus=tuple(bindus),
        total=total,
    )


def compute_all_bhinnashtakavarga(
    natal_positions: dict[Graha, "PlanetPosition"],
    ascendant: AscendantResult,
) -> dict[Graha, BhinnashtakavargaResult]:
    """Compute BAV for all seven classical planets."""
    results: dict[Graha, BhinnashtakavargaResult] = {}
    for planet in (
        Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
        Graha.JUPITER, Graha.VENUS, Graha.SATURN,
    ):
        results[planet] = compute_bhinnashtakavarga(
            planet, natal_positions, ascendant
        )
    return results