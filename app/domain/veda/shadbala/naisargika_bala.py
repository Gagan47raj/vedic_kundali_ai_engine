"""Naisargika Bala — natural strength.

Fixed ranking:
Sun > Moon > Venus > Jupiter > Mercury > Mars > Saturn.

Values in rupas (approximate classical values):
Sun: 60, Moon: 51.43, Venus: 42.86, Jupiter: 34.29,
Mercury: 25.71, Mars: 17.14, Saturn: 8.57.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha


# Natural strength in shashtiamsas (out of 60)
NAISARGIKA_BALA: dict[Graha, float] = {
    Graha.SUN: 60.0,
    Graha.MOON: 51.43,
    Graha.VENUS: 42.86,
    Graha.JUPITER: 34.29,
    Graha.MERCURY: 25.71,
    Graha.MARS: 17.14,
    Graha.SATURN: 8.57,
}


@dataclass(frozen=True)
class NaisargikaBalaResult:
    """Naisargika Bala for one planet.

    planet: the planet.
    naisargika_bala: natural strength in rupas (0-1).
    """
    planet: Graha
    naisargika_bala: float


def compute_naisargika_bala(planet: Graha) -> NaisargikaBalaResult:
    """Compute Naisargika Bala for a planet.

    This is a fixed value per planet, independent of chart position.
    """
    # Convert shashtiamsas to rupas (divide by 60)
    bala = NAISARGIKA_BALA[planet] / 60.0
    return NaisargikaBalaResult(
        planet=planet,
        naisargika_bala=bala,
    )