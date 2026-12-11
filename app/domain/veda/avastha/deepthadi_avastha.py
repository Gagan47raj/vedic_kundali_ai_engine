"""Deepthadi Avastha — luminosity states of planets.

Based on dignity:
- Exalted / Mool Trikona -> Deepta (bright)
- Own sign -> Swastha (comfortable)
- Friendly sign -> Mudita (delighted)
- Neutral sign -> Shanta (peaceful)
- Enemy sign -> Peedita (afflicted)
- Debilitated -> Khala (mischievous)
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.dignity import classify_dignity


@dataclass(frozen=True)
class DeepthadiAvasthaResult:
    """Deepthadi Avastha for one planet.

    planet: the planet.
    avastha: the luminosity state (Deepta, Swastha, etc.).
    dignity_primary: the primary dignity state from Phase 4.7.
    """
    planet: Graha
    avastha: str
    dignity_primary: str


def compute_deepthadi_avastha(
    planet: Graha,
    position: PlanetPosition,
) -> DeepthadiAvasthaResult:
    """Compute Deepthadi Avastha for one planet.

    Uses the dignity classification from Phase 4.7.
    """
    from app.domain.veda.sign import longitude_to_sign

    sign = longitude_to_sign(position.longitude)
    dignity = classify_dignity(planet, sign.sign_index, sign.degree_in_sign)

    mapping = {
        "exalted": "Deepta",
        "mool_trikona": "Deepta",
        "own_sign": "Swastha",
        "friendly": "Mudita",
        "neutral": "Shanta",
        "enemy": "Peedita",
        "debilitated": "Khala",
    }

    avastha = mapping.get(dignity.primary, "Shanta")

    return DeepthadiAvasthaResult(
        planet=planet,
        avastha=avastha,
        dignity_primary=dignity.primary,
    )