"""Manglik Dosha (Kuja Dosha) — Mars affliction for marriage.

Mars in the 1st, 4th, 7th, 8th, or 12th house from the Ascendant.
Severity:
- 7th house: Strong
- 1st, 4th, 8th: Moderate
- 12th: Mild

Cancellation rules (simplified):
- Mars in Aries, Scorpio, or Capricorn (own/exalted) reduces severity.
"""

from app.domain.charts.d1 import house_for_sign
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.dignity import classify_dignity
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.doshas.types import DoshaResult


# Houses that cause Manglik Dosha
MANGLIK_HOUSES: frozenset[int] = frozenset({1, 4, 7, 8, 12})

# Severity by house
SEVERITY_BY_HOUSE: dict[int, str] = {
    1: "Moderate",
    4: "Moderate",
    7: "Strong",
    8: "Moderate",
    12: "Mild",
}


def detect_manglik_dosha(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[DoshaResult]:
    """Detect Manglik Dosha from Mars placement."""
    mars_pos = natal_positions[Graha.MARS]
    mars_sign = longitude_to_sign(mars_pos.longitude)
    house = house_for_sign(mars_sign.sign_index, ascendant.sign_index)

    if house not in MANGLIK_HOUSES:
        return []

    severity = SEVERITY_BY_HOUSE[house]

    # Cancellation: Mars in own sign or exalted reduces severity
    dignity = classify_dignity(
        Graha.MARS, mars_sign.sign_index, mars_sign.degree_in_sign
    )
    if dignity.is_own_sign or dignity.is_exalted:
        severity = "Cancelled"
        description = (
            f"Manglik Dosha cancelled: Mars in own/exalted sign "
            f"({mars_sign.sign_name}) in house {house}"
        )
    else:
        description = (
            f"Manglik Dosha: Mars in house {house} "
            f"({severity} severity)"
        )

    return [DoshaResult(
        name="Manglik Dosha",
        severity=severity,
        planets=(Graha.MARS,),
        houses=(house,),
        description=description,
    )]