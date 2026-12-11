"""Pancha Mahapurusha Yogas — five great combinations."""

from app.domain.charts.d1 import house_for_sign
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.dignity import classify_dignity
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.yogas.types import YogaResult


# Kendra houses
KENDRAS: frozenset[int] = frozenset({1, 4, 7, 10})

# Planet -> Yoga name
MAHAPURUSHA_MAP: dict[Graha, str] = {
    Graha.MARS: "Ruchaka",
    Graha.MERCURY: "Bhadra",
    Graha.JUPITER: "Hamsa",
    Graha.VENUS: "Malavya",
    Graha.SATURN: "Sasa",
}


def detect_mahapurusha_yogas(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[YogaResult]:
    """Detect Pancha Mahapurusha Yogas.

    A planet in own sign or exaltation in a kendra house.
    """
    results: list[YogaResult] = []

    for planet, yoga_name in MAHAPURUSHA_MAP.items():
        pos = natal_positions[planet]
        sign = longitude_to_sign(pos.longitude)
        house = house_for_sign(sign.sign_index, ascendant.sign_index)

        if house not in KENDRAS:
            continue

        dignity = classify_dignity(planet, sign.sign_index, sign.degree_in_sign)
        if dignity.is_own_sign or dignity.is_exalted:
            results.append(YogaResult(
                name=f"{yoga_name} Yoga",
                category="Mahapurusha",
                planets=(planet,),
                description=(
                    f"{planet.name} in {sign.sign_name} "
                    f"(own/exalted) in house {house} — {yoga_name} Yoga"
                ),
                strength="strong",
            ))

    return results