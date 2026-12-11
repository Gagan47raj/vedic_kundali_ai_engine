"""Avastha orchestrator — combines Baladi and Deepthadi states."""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.avastha.baladi_avastha import (
    BaladiAvasthaResult,
    compute_baladi_avastha,
)
from app.domain.veda.avastha.deepthadi_avastha import (
    DeepthadiAvasthaResult,
    compute_deepthadi_avastha,
)


@dataclass(frozen=True)
class AvasthaResult:
    """Complete Avastha for one planet.

    planet: the planet.
    baladi: Baladi Avastha (age state).
    deepthadi: Deepthadi Avastha (luminosity state).
    """
    planet: Graha
    baladi: BaladiAvasthaResult
    deepthadi: DeepthadiAvasthaResult


def compute_all_avastha(
    natal_positions: dict[Graha, PlanetPosition],
) -> dict[Graha, AvasthaResult]:
    """Compute complete Avastha for all seven planets."""
    results: dict[Graha, AvasthaResult] = {}
    for planet in (
        Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
        Graha.JUPITER, Graha.VENUS, Graha.SATURN,
    ):
        pos = natal_positions[planet]
        results[planet] = AvasthaResult(
            planet=planet,
            baladi=compute_baladi_avastha(planet, pos),
            deepthadi=compute_deepthadi_avastha(planet, pos),
        )
    return results