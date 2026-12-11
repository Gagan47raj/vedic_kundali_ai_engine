"""Raja Yogas — combinations for power and authority."""

from app.domain.charts.d1 import house_for_sign
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign
from app.domain.veda.yogas.types import YogaResult


# Kendra houses (1, 4, 7, 10)
KENDRAS: frozenset[int] = frozenset({1, 4, 7, 10})
# Trikona houses (1, 5, 9)
TRIKONAS: frozenset[int] = frozenset({1, 5, 9})


def detect_benefic_in_kendra_yoga(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[YogaResult]:
    """Detect Benefic in Kendra Yoga.

    Jupiter, Venus, or Mercury in a kendra house (1, 4, 7, 10).
    """
    results = []
    for planet in (Graha.JUPITER, Graha.VENUS, Graha.MERCURY):
        pos = natal_positions[planet]
        sign = longitude_to_sign(pos.longitude)
        house = house_for_sign(sign.sign_index, ascendant.sign_index)
        if house in KENDRAS:
            results.append(YogaResult(
                name="Benefic in Kendra Yoga",
                category="Raja",
                planets=(planet,),
                description=f"{planet.name} in kendra house {house}",
                strength="moderate",
            ))
    return results

def detect_kendra_trikona_yoga(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[YogaResult]:
    """Detect Kendra-Trikona Yoga.

    A planet in a kendra and another in a trikona are conjunct or
    in mutual aspect.
    """
    results: list[YogaResult] = []

    # Map planets to houses
    planet_houses: dict[Graha, int] = {}
    for planet, pos in natal_positions.items():
        sign = longitude_to_sign(pos.longitude)
        planet_houses[planet] = house_for_sign(sign.sign_index, ascendant.sign_index)

    # Find kendra planets and trikona planets
    kendra_planets = [p for p, h in planet_houses.items() if h in KENDRAS]
    trikona_planets = [p for p, h in planet_houses.items() if h in TRIKONAS]

    for kp in kendra_planets:
        for tp in trikona_planets:
            if kp == tp:
                continue
            # Conjunction: same house
            if planet_houses[kp] == planet_houses[tp]:
                results.append(YogaResult(
                    name="Kendra-Trikona Yoga",
                    category="Raja",
                    planets=(kp, tp),
                    description=(
                        f"{kp.name} (kendra) and {tp.name} (trikona) "
                        f"conjunct in house {planet_houses[kp]}"
                    ),
                    strength="strong",
                ))

    return results


def detect_dharma_karmadhipati_yoga(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[YogaResult]:
    """Detect Dharma-Karmadhipati Yoga.

    The 9th lord and 10th lord are in conjunction or mutual aspect.
    """
    from app.domain.charts.d1 import house_sign_table

    sign_table = house_sign_table(ascendant.sign_index)
    sign_9 = sign_table[9]
    sign_10 = sign_table[10]
    lord_9 = SIGN_LORDS[sign_9]
    lord_10 = SIGN_LORDS[sign_10]

    # Map lord names to Graha
    lord_map = {
        "Sun": Graha.SUN, "Moon": Graha.MOON, "Mars": Graha.MARS,
        "Mercury": Graha.MERCURY, "Jupiter": Graha.JUPITER,
        "Venus": Graha.VENUS, "Saturn": Graha.SATURN,
    }
    l9 = lord_map[lord_9]
    l10 = lord_map[lord_10]

    if l9 == l10:
        return []  # Same lord (e.g., both ruled by Jupiter) — not a yoga

    # Check conjunction
    l9_sign = longitude_to_sign(natal_positions[l9].longitude).sign_index
    l10_sign = longitude_to_sign(natal_positions[l10].longitude).sign_index
    if l9_sign == l10_sign:
        return [YogaResult(
            name="Dharma-Karmadhipati Yoga",
            category="Raja",
            planets=(l9, l10),
            description=(
                f"9th lord {l9.name} and 10th lord {l10.name} "
                f"conjunct in {longitude_to_sign(natal_positions[l9].longitude).sign_name}"
            ),
            strength="strong",
        )]

    return []

