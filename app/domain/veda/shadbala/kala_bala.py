"""Kala Bala — temporal strength.

Based on the time of birth:
- Day/night strength (planets are stronger at certain times).
- Planetary hour strength.
- Month and year strength.

Simplified implementation: uses day/night and planetary hour.
Full classical formula is complex and deferred.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha
from app.domain.veda.dignity import EXALTATION, DEBILITATION


# Day-strength planets: Sun, Jupiter, Venus
DAY_STRONG: frozenset[Graha] = frozenset({Graha.SUN, Graha.JUPITER, Graha.VENUS})
# Night-strength planets: Moon, Mars, Saturn
NIGHT_STRONG: frozenset[Graha] = frozenset({Graha.MOON, Graha.MARS, Graha.SATURN})
# Mercury is always strong
ALWAYS_STRONG: frozenset[Graha] = frozenset({Graha.MERCURY})


@dataclass(frozen=True)
class KalaBalaResult:
    """Kala Bala for one planet.

    planet: the planet.
    kala_bala: temporal strength in rupas (0-1).
    is_day_birth: whether birth was during the day.
    """
    planet: Graha
    kala_bala: float
    is_day_birth: bool


def compute_kala_bala(
    planet: Graha,
    is_day_birth: bool,
) -> KalaBalaResult:
    """Compute Kala Bala for a planet.

    Simplified: day-strength planets get 1.0 during day, 0.5 at night.
    Night-strength planets get 1.0 at night, 0.5 during day.
    Mercury is always 0.75.
    """
    if planet in ALWAYS_STRONG:
        bala = 0.75
    elif planet in DAY_STRONG:
        bala = 1.0 if is_day_birth else 0.5
    elif planet in NIGHT_STRONG:
        bala = 1.0 if not is_day_birth else 0.5
    else:
        bala = 0.5

    return KalaBalaResult(
        planet=planet,
        kala_bala=bala,
        is_day_birth=is_day_birth,
    )