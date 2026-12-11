"""Cheshta Bala — motional strength.

Based on the planet's speed:
- Retrograde planets are strong (8 rupas).
- Direct planets with high speed are moderate.
- Stationary planets are strong.

Simplified implementation: retrograde = 1.0 rupa, direct = 0.5 rupa.
Full classical formula uses speed relative to mean speed.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition


@dataclass(frozen=True)
class CheshtaBalaResult:
    """Cheshta Bala for one planet.

    planet: the planet.
    cheshta_bala: motional strength in rupas (0-1).
    is_retrograde: whether the planet is retrograde.
    """
    planet: Graha
    cheshta_bala: float
    is_retrograde: bool


def compute_cheshta_bala(
    planet: Graha,
    position: PlanetPosition,
) -> CheshtaBalaResult:
    """Compute Cheshta Bala for a planet.

    Simplified: retrograde = 1.0 rupa, direct = 0.5 rupa.
    For Sun and Moon, Cheshta Bala is 0 (no retrograde motion).
    """
    if planet in (Graha.SUN, Graha.MOON):
        return CheshtaBalaResult(
            planet=planet,
            cheshta_bala=0.0,
            is_retrograde=False,
        )

    is_retrograde = position.speed_longitude < 0
    bala = 1.0 if is_retrograde else 0.5

    return CheshtaBalaResult(
        planet=planet,
        cheshta_bala=bala,
        is_retrograde=is_retrograde,
    )