"""Dhana Yogas — combinations for wealth."""

from app.domain.charts.d1 import house_for_sign
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.dignity import classify_dignity
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.yogas.types import YogaResult


def detect_chandra_mangala_yoga(
    natal_positions: dict[Graha, PlanetPosition],
) -> list[YogaResult]:
    """Detect Chandra-Mangala Yoga (Moon and Mars conjunct or mutual aspect)."""
    moon_sign = longitude_to_sign(natal_positions[Graha.MOON].longitude).sign_index
    mars_sign = longitude_to_sign(natal_positions[Graha.MARS].longitude).sign_index

    # Conjunction
    if moon_sign == mars_sign:
        return [YogaResult(
            name="Chandra-Mangala Yoga",
            category="Dhana",
            planets=(Graha.MOON, Graha.MARS),
            description=(
                f"Moon and Mars conjunct in {longitude_to_sign(natal_positions[Graha.MOON].longitude).sign_name}"
            ),
            strength="strong",
        )]

    # 7th aspect (mutual)
    if (moon_sign - mars_sign) % 12 == 6:
        return [YogaResult(
            name="Chandra-Mangala Yoga",
            category="Dhana",
            planets=(Graha.MOON, Graha.MARS),
            description="Moon and Mars in mutual 7th-house aspect",
            strength="moderate",
        )]

    return []


def detect_lakshmi_yoga(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[YogaResult]:
    """Detect Lakshmi Yoga.

    The 9th lord is in its own sign or exaltation, and the Ascendant
    lord is strong (not debilitated).
    """
    from app.domain.charts.d1 import house_sign_table
    from app.domain.veda.sign import SIGN_LORDS

    sign_table = house_sign_table(ascendant.sign_index)
    sign_9 = sign_table[9]
    lord_9_name = SIGN_LORDS[sign_9]

    lord_map = {
        "Sun": Graha.SUN, "Moon": Graha.MOON, "Mars": Graha.MARS,
        "Mercury": Graha.MERCURY, "Jupiter": Graha.JUPITER,
        "Venus": Graha.VENUS, "Saturn": Graha.SATURN,
    }
    lord_9 = lord_map[lord_9_name]

    # Check if 9th lord is in own sign or exalted
    l9_sign = longitude_to_sign(natal_positions[lord_9].longitude)
    dignity = classify_dignity(
        lord_9, l9_sign.sign_index, l9_sign.degree_in_sign
    )
    if not (dignity.is_own_sign or dignity.is_exalted):
        return []

    # Check Ascendant lord is not debilitated
    asc_sign = ascendant.sign_index
    lord_asc_name = SIGN_LORDS[asc_sign]
    lord_asc = lord_map[lord_asc_name]
    asc_lord_sign = longitude_to_sign(natal_positions[lord_asc].longitude)
    asc_dignity = classify_dignity(
        lord_asc, asc_lord_sign.sign_index, asc_lord_sign.degree_in_sign
    )
    if asc_dignity.is_debilitated:
        return []

    return [YogaResult(
        name="Lakshmi Yoga",
        category="Dhana",
        planets=(lord_9, lord_asc),
        description=(
            f"9th lord {lord_9.name} strong in {l9_sign.sign_name}, "
            f"Ascendant lord {lord_asc.name} not debilitated"
        ),
        strength="strong",
    )]