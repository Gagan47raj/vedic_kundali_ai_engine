"""Pitra Dosha — ancestral karma affliction.

Sun conjunct or aspected by Rahu/Ketu/Saturn, or the 9th house
afflicted by malefics.
"""

from app.domain.charts.d1 import house_for_sign
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.doshas.types import DoshaResult


def detect_pitra_dosha(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[DoshaResult]:
    """Detect Pitra Dosha."""
    sun_sign = longitude_to_sign(natal_positions[Graha.SUN].longitude).sign_index
    rahu_sign = longitude_to_sign(natal_positions[Graha.RAHU].longitude).sign_index
    ketu_sign = longitude_to_sign(natal_positions[Graha.KETU].longitude).sign_index
    saturn_sign = longitude_to_sign(natal_positions[Graha.SATURN].longitude).sign_index

    reasons: list[str] = []

    if sun_sign == rahu_sign:
        reasons.append("Sun conjunct Rahu")
    if sun_sign == ketu_sign:
        reasons.append("Sun conjunct Ketu")
    if sun_sign == saturn_sign:
        reasons.append("Sun conjunct Saturn")

    # 9th house affliction: malefic in 9th house
    for planet in (Graha.SATURN, Graha.MARS, Graha.RAHU, Graha.KETU):
        pos = natal_positions[planet]
        sign = longitude_to_sign(pos.longitude)
        house = house_for_sign(sign.sign_index, ascendant.sign_index)
        if house == 9:
            reasons.append(f"{planet.name} in 9th house")

    if not reasons:
        return []

    return [DoshaResult(
        name="Pitra Dosha",
        severity="Moderate",
        planets=(Graha.SUN,),
        houses=(9,),
        description="Pitra Dosha: " + "; ".join(reasons),
    )]