"""Baladi Avastha — age states of planets.

Each sign is divided into five 6° segments. The order of states
depends on whether the sign is odd or even:
- Odd signs (Aries, Gemini, Leo, Libra, Sagittarius, Aquarius):
  Bala (0-6), Kumara (6-12), Yuva (12-18), Vriddha (18-24), Mrita (24-30)
- Even signs (Taurus, Cancer, Virgo, Scorpio, Capricorn, Pisces):
  Mrita (0-6), Vriddha (6-12), Yuva (12-18), Kumara (18-24), Bala (24-30)
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign


# Odd sign sequence (0-based sign index is even -> odd in 1-based)
ODD_SEQUENCE: tuple[str, ...] = ("Bala", "Kumara", "Yuva", "Vriddha", "Mrita")
# Even sign sequence (reversed)
EVEN_SEQUENCE: tuple[str, ...] = ("Mrita", "Vriddha", "Yuva", "Kumara", "Bala")


@dataclass(frozen=True)
class BaladiAvasthaResult:
    """Baladi Avastha for one planet.

    planet: the planet.
    avastha: the age state (Bala, Kumara, Yuva, Vriddha, Mrita).
    degree_in_sign: degrees within the sign.
    is_odd_sign: whether the sign is odd (1-based).
    """
    planet: Graha
    avastha: str
    degree_in_sign: float
    is_odd_sign: bool


def compute_baladi_avastha(
    planet: Graha,
    position: PlanetPosition,
) -> BaladiAvasthaResult:
    """Compute Baladi Avastha for one planet.

    Args:
        planet: the planet.
        position: the planet's sidereal position.

    Returns:
        BaladiAvasthaResult with the age state.
    """
    sign = longitude_to_sign(position.longitude)
    degree = sign.degree_in_sign
    segment = int(degree / 6.0)  # 0-4

    # 0-based sign index is even for 1-based odd signs
    is_odd_sign = (sign.sign_index % 2) == 0

    sequence = ODD_SEQUENCE if is_odd_sign else EVEN_SEQUENCE
    avastha = sequence[segment]

    return BaladiAvasthaResult(
        planet=planet,
        avastha=avastha,
        degree_in_sign=degree,
        is_odd_sign=is_odd_sign,
    )