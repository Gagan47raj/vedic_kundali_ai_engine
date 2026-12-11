"""Guru Chandal Dosha — Jupiter conjunct Rahu or Ketu."""

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.doshas.types import DoshaResult


def detect_guru_chandal_dosha(
    natal_positions: dict[Graha, PlanetPosition],
) -> list[DoshaResult]:
    """Detect Guru Chandal Dosha."""
    jupiter_sign = longitude_to_sign(natal_positions[Graha.JUPITER].longitude).sign_index
    rahu_sign = longitude_to_sign(natal_positions[Graha.RAHU].longitude).sign_index
    ketu_sign = longitude_to_sign(natal_positions[Graha.KETU].longitude).sign_index

    results: list[DoshaResult] = []

    if jupiter_sign == rahu_sign:
        results.append(DoshaResult(
            name="Guru Chandal Dosha (Jupiter-Rahu)",
            severity="Moderate",
            planets=(Graha.JUPITER, Graha.RAHU),
            houses=(),
            description="Jupiter conjunct Rahu — misused wisdom",
        ))
    if jupiter_sign == ketu_sign:
        results.append(DoshaResult(
            name="Guru Chandal Dosha (Jupiter-Ketu)",
            severity="Moderate",
            planets=(Graha.JUPITER, Graha.KETU),
            houses=(),
            description="Jupiter conjunct Ketu — spiritual confusion",
        ))

    return results