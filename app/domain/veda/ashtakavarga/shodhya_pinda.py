"""Shodhya Pinda — the final Ashtakavarga strength metric.

Shodhya Pinda combines the Ekadhipatya-reduced bindus with sign
weights (Rasi Gunakara) and planet weights (Graha Gunakara).

Formula:
    Shodhya Pinda = Σ (reduced_bindu[i] × rasi_gunakara[i]) × graha_gunakara

Source: B.V. Raman, "Ashtakavarga System of Prediction", Chapter 29.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha
from app.domain.veda.ashtakavarga.shodhana import ShodhanaResult
from app.domain.veda.sign import SIGN_NAMES


# Rasi Gunakara (sign weights) — classical values.
# Index 0 = Aries, index 11 = Pisces.
RASI_GUNAKARA: tuple[int, ...] = (
    7, 10, 8, 4, 10, 5, 7, 8, 9, 5, 11, 12,
)


# Graha Gunakara (planet weights) — classical values.
GRAHA_GUNAKARA: dict[Graha, int] = {
    Graha.SUN: 5,
    Graha.MOON: 5,
    Graha.MARS: 8,
    Graha.MERCURY: 5,
    Graha.JUPITER: 10,
    Graha.VENUS: 7,
    Graha.SATURN: 5,
}


@dataclass(frozen=True)
class ShodhyaPindaResult:
    """Shodhya Pinda for one planet.

    planet: the planet.
    shodhya_pinda: the final strength value.
    reduced_bindus: the Ekadhipatya-reduced bindus used.
    rasi_gunakara_products: the per-sign products (for debugging).
    """
    planet: Graha
    shodhya_pinda: int
    reduced_bindus: tuple[int, ...]
    rasi_gunakara_products: tuple[int, ...]


def compute_shodhya_pinda(
    shodhana: ShodhanaResult,
) -> ShodhyaPindaResult:
    """Compute Shodhya Pinda for a planet from its Shodhana result.

    Args:
        shodhana: the ShodhanaResult from Phase 8.3.

    Returns:
        ShodhyaPindaResult with the final strength value.
    """
    planet = shodhana.planet
    reduced = shodhana.ekadhipatya_bindus
    graha_weight = GRAHA_GUNAKARA[planet]

    products: list[int] = []
    total = 0
    for i in range(12):
        product = reduced[i] * RASI_GUNAKARA[i]
        products.append(product)
        total += product

    shodhya_pinda = total * graha_weight

    return ShodhyaPindaResult(
        planet=planet,
        shodhya_pinda=shodhya_pinda,
        reduced_bindus=reduced,
        rasi_gunakara_products=tuple(products),
    )


def compute_all_shodhya_pinda(
    shodhana_results: dict[Graha, ShodhanaResult],
) -> dict[Graha, ShodhyaPindaResult]:
    """Compute Shodhya Pinda for all seven planets."""
    return {
        planet: compute_shodhya_pinda(shodhana)
        for planet, shodhana in shodhana_results.items()
    }