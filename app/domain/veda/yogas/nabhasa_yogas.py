"""Nabhasa Yogas — planetary distribution combinations."""

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.yogas.types import YogaResult


# Sign modality: 0 = movable, 1 = fixed, 2 = dual
def _modality(sign_index: int) -> int:
    return sign_index % 3


def detect_nabhasa_yogas(
    natal_positions: dict[Graha, PlanetPosition],
) -> list[YogaResult]:
    """Detect Nabhasa Yogas (Rajju, Musala, Nala).

    Rajju: all planets in movable signs.
    Musala: all planets in fixed signs.
    Nala: all planets in dual signs.
    """
    results: list[YogaResult] = []

    modalities = set()
    for planet, pos in natal_positions.items():
        if planet in (Graha.RAHU, Graha.KETU):
            continue
        sign = longitude_to_sign(pos.longitude)
        modalities.add(_modality(sign.sign_index))

    if len(modalities) == 1:
        mod = modalities.pop()
        if mod == 0:
            results.append(YogaResult(
                name="Rajju Yoga",
                category="Nabhasa",
                planets=tuple(Graha),
                description="All planets in movable signs",
                strength="strong",
            ))
        elif mod == 1:
            results.append(YogaResult(
                name="Musala Yoga",
                category="Nabhasa",
                planets=tuple(Graha),
                description="All planets in fixed signs",
                strength="strong",
            ))
        elif mod == 2:
            results.append(YogaResult(
                name="Nala Yoga",
                category="Nabhasa",
                planets=tuple(Graha),
                description="All planets in dual signs",
                strength="strong",
            ))

    return results