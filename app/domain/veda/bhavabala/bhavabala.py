"""Bhavabala computation — house strength.

Simplified implementation:
- Bhavadhipati Bala: the Shadbala total of the house lord.
- Bhava Yuti Bala: +0.5 per benefic planet in the house, -0.5 per malefic.
- Bhava Drishti Bala: +0.25 per benefic aspect, -0.25 per malefic aspect.

The total is in rupas. Higher is stronger.
"""

from dataclasses import dataclass

from app.domain.charts.d1 import house_for_sign
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.shadbala.shadbala import ShadbalaResult, compute_shadbala
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign


# Benefic planets for Bhavabala
BENEFICS: frozenset[Graha] = frozenset({Graha.JUPITER, Graha.VENUS, Graha.MERCURY})
# Malefic planets for Bhavabala
MALEFICS: frozenset[Graha] = frozenset({Graha.SUN, Graha.MARS, Graha.SATURN})


@dataclass(frozen=True)
class BhavabalaResult:
    """Bhavabala for one house.

    house_number: 1-based house number.
    sign_index: 0-based sign index occupying the house.
    sign_name: English sign name.
    house_lord: the ruling planet of the house.
    bhavadhipati_bala: the Shadbala total of the house lord.
    bhava_yuti_bala: conjunction strength from planets in the house.
    bhava_drishti_bala: aspect strength from planets aspecting the house.
    total_rupas: sum of all components.
    """
    house_number: int
    sign_index: int
    sign_name: str
    house_lord: str
    bhavadhipati_bala: float
    bhava_yuti_bala: float
    bhava_drishti_bala: float
    total_rupas: float


def compute_bhavabala(
    house_number: int,
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
    shadbala_results: dict[Graha, ShadbalaResult] | None = None,
) -> BhavabalaResult:
    """Compute Bhavabala for one house.

    Args:
        house_number: 1-based house number (1-12).
        natal_positions: dict of Graha -> PlanetPosition from birth.
        ascendant: AscendantResult for the natal Ascendant.
        shadbala_results: optional pre-computed Shadbala. If None,
            computes Shadbala for the house lord on the fly.

    Returns:
        BhavabalaResult for the house.
    """
    from app.domain.charts.d1 import house_sign_table

    # Determine the sign occupying this house
    sign_table = house_sign_table(ascendant.sign_index)
    sign_index = sign_table[house_number]
    sign_name = longitude_to_sign(sign_index * 30.0).sign_name
    lord_name = SIGN_LORDS[sign_index]

    # Map lord name to Graha enum
    lord_graha_map = {
        "Sun": Graha.SUN, "Moon": Graha.MOON, "Mars": Graha.MARS,
        "Mercury": Graha.MERCURY, "Jupiter": Graha.JUPITER,
        "Venus": Graha.VENUS, "Saturn": Graha.SATURN,
    }
    lord_graha = lord_graha_map[lord_name]

    # Bhavadhipati Bala: Shadbala of the house lord
    if shadbala_results is not None:
        bhavadhipati_bala = shadbala_results[lord_graha].total_rupas
    else:
        lord_shadbala = compute_shadbala(
            lord_graha, natal_positions[lord_graha], ascendant
        )
        bhavadhipati_bala = lord_shadbala.total_rupas

    # Bhava Yuti Bala: benefic/malefic planets in the house
    yuti_bala = 0.0
    for planet, pos in natal_positions.items():
        planet_sign = longitude_to_sign(pos.longitude).sign_index
        if planet_sign == sign_index:
            if planet in BENEFICS:
                yuti_bala += 0.5
            elif planet in MALEFICS:
                yuti_bala -= 0.5

    # Bhava Drishti Bala: aspects to the house
    # Simplified: 7th-house aspect only
    drishti_bala = 0.0
    target_house = house_number
    for planet, pos in natal_positions.items():
        planet_sign = longitude_to_sign(pos.longitude).sign_index
        planet_house = house_for_sign(planet_sign, ascendant.sign_index)
        # 7th aspect: planet aspects 6 houses ahead
        aspected_house = ((planet_house + 6 - 1) % 12) + 1
        if aspected_house == target_house:
            if planet in BENEFICS:
                drishti_bala += 0.25
            elif planet in MALEFICS:
                drishti_bala -= 0.25

    total = bhavadhipati_bala + yuti_bala + drishti_bala

    return BhavabalaResult(
        house_number=house_number,
        sign_index=sign_index,
        sign_name=sign_name,
        house_lord=lord_name,
        bhavadhipati_bala=bhavadhipati_bala,
        bhava_yuti_bala=yuti_bala,
        bhava_drishti_bala=drishti_bala,
        total_rupas=total,
    )


def compute_all_bhavabala(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> dict[int, BhavabalaResult]:
    """Compute Bhavabala for all 12 houses.

    Pre-computes Shadbala for all seven planets once, then uses it
    for each house lord.
    """
    # Pre-compute Shadbala for all seven planets
    shadbala_results: dict[Graha, ShadbalaResult] = {}
    for planet in (
        Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
        Graha.JUPITER, Graha.VENUS, Graha.SATURN,
    ):
        shadbala_results[planet] = compute_shadbala(
            planet, natal_positions[planet], ascendant
        )

    # Compute Bhavabala for each house
    results: dict[int, BhavabalaResult] = {}
    for house in range(1, 13):
        results[house] = compute_bhavabala(
            house, natal_positions, ascendant, shadbala_results
        )

    return results