"""Vimsopaka Bala — 20-point strength across divisional charts.

Shadvarga variant: D1, D2, D3, D9, D12, D30.

For each planet, the score starts at 0. For each divisional chart:
- Exaltation or Mool Trikona: +full weight
- Own sign: +0.75 × weight
- Friendly sign: +0.5 × weight
- Neutral sign: +0.25 × weight
- Enemy sign: +0.125 × weight
- Debilitation: +0

The sum is the Vimsopaka Bala, out of 20.
"""

from dataclasses import dataclass

from app.domain.charts.divisional.d12 import longitude_to_d12_sign
from app.domain.charts.divisional.d2 import longitude_to_d2_sign
from app.domain.charts.divisional.d3 import longitude_to_d3_sign
from app.domain.charts.divisional.d30 import longitude_to_d30_sign
from app.domain.charts.divisional.d9 import longitude_to_d9_sign
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.dignity import classify_dignity
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign


# Shadvarga weights (sum = 20)
SHADVARGA_WEIGHTS: dict[str, float] = {
    "D1": 6.0,
    "D2": 2.0,
    "D3": 4.0,
    "D9": 5.0,
    "D12": 2.0,
    "D30": 1.0,
}


# Dignity multipliers (fraction of full weight)
DIGNITY_MULTIPLIER: dict[str, float] = {
    "exalted": 1.0,
    "mool_trikona": 1.0,
    "own_sign": 0.75,
    "friendly": 0.5,
    "neutral": 0.25,
    "enemy": 0.125,
    "debilitated": 0.0,
}


# Natural friendship between planets (simplified)
FRIENDSHIP: dict[Graha, dict[Graha, str]] = {
    Graha.SUN: {
        Graha.MOON: "friendly", Graha.MARS: "friendly", Graha.JUPITER: "friendly",
        Graha.MERCURY: "neutral", Graha.VENUS: "enemy", Graha.SATURN: "enemy",
    },
    Graha.MOON: {
        Graha.SUN: "friendly", Graha.MERCURY: "friendly",
        Graha.MARS: "neutral", Graha.JUPITER: "neutral",
        Graha.VENUS: "neutral", Graha.SATURN: "neutral",
    },
    Graha.MARS: {
        Graha.SUN: "friendly", Graha.MOON: "friendly", Graha.JUPITER: "friendly",
        Graha.VENUS: "neutral", Graha.MERCURY: "enemy", Graha.SATURN: "enemy",
    },
    Graha.MERCURY: {
        Graha.SUN: "friendly", Graha.VENUS: "friendly",
        Graha.MARS: "neutral", Graha.JUPITER: "neutral",
        Graha.MOON: "enemy", Graha.SATURN: "neutral",
    },
    Graha.JUPITER: {
        Graha.SUN: "friendly", Graha.MOON: "friendly", Graha.MARS: "friendly",
        Graha.SATURN: "neutral", Graha.MERCURY: "enemy", Graha.VENUS: "enemy",
    },
    Graha.VENUS: {
        Graha.MERCURY: "friendly", Graha.SATURN: "friendly",
        Graha.MARS: "neutral", Graha.JUPITER: "neutral",
        Graha.SUN: "enemy", Graha.MOON: "enemy",
    },
    Graha.SATURN: {
        Graha.MERCURY: "friendly", Graha.VENUS: "friendly",
        Graha.JUPITER: "neutral", Graha.SUN: "enemy",
        Graha.MOON: "enemy", Graha.MARS: "enemy",
    },
}


def _dignity_for_divisional_sign(
    planet: Graha, sign_index: int
) -> str:
    """Determine dignity for a planet in a given divisional sign."""
    # Use Phase 4.7's classify_dignity with a representative degree
    # (the exact degree within the sign doesn't affect sign-level dignity
    # for exaltation/debilitation/own sign, only Mool Trikona).
    # For Vimsopaka Bala, we use sign-level dignity.
    from app.domain.veda.dignity import (
        DEBILITATION, EXALTATION, MOOL_TRIKONA, OWN_SIGNS,
    )

    # Exaltation
    exalt_sign, _ = EXALTATION[planet]
    if sign_index == exalt_sign:
        return "exalted"

    # Debilitation
    debil_sign, _ = DEBILITATION[planet]
    if sign_index == debil_sign:
        return "debilitated"

    # Own sign
    if sign_index in OWN_SIGNS[planet]:
        return "own_sign"

    # Mool Trikona (sign-level only — if the planet's MT sign)
    mool = MOOL_TRIKONA[planet]
    if mool is not None:
        mool_sign, _, _ = mool
        if sign_index == mool_sign:
            return "mool_trikona"

    # Friendship: based on the sign lord
    lord_name = SIGN_LORDS[sign_index]
    lord_map = {
        "Sun": Graha.SUN, "Moon": Graha.MOON, "Mars": Graha.MARS,
        "Mercury": Graha.MERCURY, "Jupiter": Graha.JUPITER,
        "Venus": Graha.VENUS, "Saturn": Graha.SATURN,
    }
    lord_graha = lord_map[lord_name]
    if lord_graha == planet:
        return "own_sign"
    return FRIENDSHIP[planet].get(lord_graha, "neutral")


@dataclass(frozen=True)
class VimsopakaResult:
    """Vimsopaka Bala for one planet.

    planet: the planet.
    d1_score: D1 contribution.
    d2_score: D2 contribution.
    d3_score: D3 contribution.
    d9_score: D9 contribution.
    d12_score: D12 contribution.
    d30_score: D30 contribution.
    total_score: sum of all six (max 20).
    """
    planet: Graha
    d1_score: float
    d2_score: float
    d3_score: float
    d9_score: float
    d12_score: float
    d30_score: float
    total_score: float


def compute_vimsopaka_bala(
    planet: Graha,
    position: PlanetPosition,
) -> VimsopakaResult:
    """Compute Vimsopaka Bala for one planet.

    Uses Shadvarga (D1, D2, D3, D9, D12, D30) with weights summing to 20.
    """
    d1_sign = longitude_to_sign(position.longitude).sign_index
    d2_sign = longitude_to_d2_sign(position.longitude)
    d3_sign = longitude_to_d3_sign(position.longitude)
    d9_sign = longitude_to_d9_sign(position.longitude)
    d12_sign = longitude_to_d12_sign(position.longitude)
    d30_sign = longitude_to_d30_sign(position.longitude)

    scores: dict[str, float] = {}
    for varga, sign in [
        ("D1", d1_sign), ("D2", d2_sign), ("D3", d3_sign),
        ("D9", d9_sign), ("D12", d12_sign), ("D30", d30_sign),
    ]:
        dignity = _dignity_for_divisional_sign(planet, sign)
        multiplier = DIGNITY_MULTIPLIER[dignity]
        scores[varga] = SHADVARGA_WEIGHTS[varga] * multiplier

    total = sum(scores.values())

    return VimsopakaResult(
        planet=planet,
        d1_score=scores["D1"],
        d2_score=scores["D2"],
        d3_score=scores["D3"],
        d9_score=scores["D9"],
        d12_score=scores["D12"],
        d30_score=scores["D30"],
        total_score=total,
    )


def compute_all_vimsopaka_bala(
    natal_positions: dict[Graha, PlanetPosition],
) -> dict[Graha, VimsopakaResult]:
    """Compute Vimsopaka Bala for all seven planets."""
    return {
        planet: compute_vimsopaka_bala(planet, natal_positions[planet])
        for planet in (
            Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
            Graha.JUPITER, Graha.VENUS, Graha.SATURN,
        )
    }