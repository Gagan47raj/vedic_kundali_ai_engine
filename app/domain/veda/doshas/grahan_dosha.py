"""Grahan Dosha — Sun or Moon conjunct Rahu or Ketu."""

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign
from app.domain.veda.doshas.types import DoshaResult


def detect_grahan_dosha(
    natal_positions: dict[Graha, PlanetPosition],
) -> list[DoshaResult]:
    """Detect Grahan Dosha from Sun/Moon conjunct Rahu/Ketu."""
    results: list[DoshaResult] = []

    sun_sign = longitude_to_sign(natal_positions[Graha.SUN].longitude).sign_index
    moon_sign = longitude_to_sign(natal_positions[Graha.MOON].longitude).sign_index
    rahu_sign = longitude_to_sign(natal_positions[Graha.RAHU].longitude).sign_index
    ketu_sign = longitude_to_sign(natal_positions[Graha.KETU].longitude).sign_index

    if sun_sign == rahu_sign:
        results.append(DoshaResult(
            name="Grahan Dosha (Sun-Rahu)",
            severity="Strong",
            planets=(Graha.SUN, Graha.RAHU),
            houses=(),
            description="Sun conjunct Rahu — solar eclipse combination",
        ))
    if sun_sign == ketu_sign:
        results.append(DoshaResult(
            name="Grahan Dosha (Sun-Ketu)",
            severity="Strong",
            planets=(Graha.SUN, Graha.KETU),
            houses=(),
            description="Sun conjunct Ketu — solar eclipse combination",
        ))
    if moon_sign == rahu_sign:
        results.append(DoshaResult(
            name="Grahan Dosha (Moon-Rahu)",
            severity="Moderate",
            planets=(Graha.MOON, Graha.RAHU),
            houses=(),
            description="Moon conjunct Rahu — lunar eclipse combination",
        ))
    if moon_sign == ketu_sign:
        results.append(DoshaResult(
            name="Grahan Dosha (Moon-Ketu)",
            severity="Moderate",
            planets=(Graha.MOON, Graha.KETU),
            houses=(),
            description="Moon conjunct Ketu — lunar eclipse combination",
        ))

    return results