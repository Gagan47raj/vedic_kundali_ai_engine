"""Planetary dignity classification.

Classifies each graha's dignity based on its sign and degree:
- Exaltation (uchcha): the sign where the planet is strongest
- Debilitation (neecha): the opposite sign
- Own sign (swakshetra): the sign(s) the planet rules
- Mool Trikona: a specific degree zone within a sign where the
  planet is especially strong
- Neutral: none of the above

Priority (for the `primary` field):
    mool_trikona > exalted > own_sign > debilitated > neutral

A planet can have multiple states (e.g., Sun in Leo 15° is both
exalted and in Mool Trikona; the primary is mool_trikona).

Rahu and Ketu have only exaltation/debilitation. They have no
own sign or Mool Trikona in classical Parashari. This module
documents that convention.

Reference: standard Parashari tables, as in Brihat Parashara Hora Shastra.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha
from app.domain.veda.sign import SIGN_NAMES


# Exaltation: graha -> (sign_index, exact_degree)
EXALTATION: dict[Graha, tuple[int, float]] = {
    Graha.SUN: (0, 10.0),      # Aries 10°
    Graha.MOON: (1, 3.0),      # Taurus 3°
    Graha.MARS: (9, 28.0),     # Capricorn 28°
    Graha.MERCURY: (5, 15.0),  # Virgo 15°
    Graha.JUPITER: (3, 5.0),   # Cancer 5°
    Graha.VENUS: (11, 27.0),   # Pisces 27°
    Graha.SATURN: (6, 20.0),   # Libra 20°
    Graha.RAHU: (1, 20.0),     # Taurus (degree varies by school)
    Graha.KETU: (7, 20.0),     # Scorpio (degree varies by school)
}

# Debilitation: the opposite sign of exaltation
DEBILITATION: dict[Graha, tuple[int, float]] = {
    graha: ((sign_index + 6) % 12, degree)
    for graha, (sign_index, degree) in EXALTATION.items()
}

# Own signs
OWN_SIGNS: dict[Graha, tuple[int, ...]] = {
    Graha.SUN: (4,),         # Leo
    Graha.MOON: (3,),        # Cancer
    Graha.MARS: (0, 7),      # Aries, Scorpio
    Graha.MERCURY: (2, 5),   # Gemini, Virgo
    Graha.JUPITER: (8, 11),  # Sagittarius, Pisces
    Graha.VENUS: (1, 6),     # Taurus, Libra
    Graha.SATURN: (9, 10),   # Capricorn, Aquarius
    Graha.RAHU: (),          # no classical own sign
    Graha.KETU: (),          # no classical own sign
}

# Mool Trikona: graha -> (sign_index, min_degree, max_degree)
MOOL_TRIKONA: dict[Graha, tuple[int, float, float] | None] = {
    Graha.SUN: (4, 0.0, 20.0),        # Leo 0°–20°
    Graha.MOON: (1, 4.0, 30.0),       # Taurus 4°–30°
    Graha.MARS: (0, 0.0, 12.0),       # Aries 0°–12°
    Graha.MERCURY: (5, 16.0, 20.0),   # Virgo 16°–20°
    Graha.JUPITER: (8, 0.0, 10.0),    # Sagittarius 0°–10°
    Graha.VENUS: (6, 0.0, 15.0),      # Libra 0°–15°
    Graha.SATURN: (10, 0.0, 20.0),    # Aquarius 0°–20°
    Graha.RAHU: None,
    Graha.KETU: None,
}


# Priority order for the primary field (higher index = higher priority)
_STATE_PRIORITY = ("debilitated", "own_sign", "exalted", "mool_trikona")

def _circular_distance(a: float, b: float) -> float:
    """Shortest angular distance between two longitudes, in [0, 180]."""
    diff = abs(a - b) % 360.0
    return min(diff, 360.0 - diff)

@dataclass(frozen=True)
class DignityStatus:
    """Dignity classification for a single graha.

    states: all applicable dignity states. Empty tuple = neutral.
    primary: highest-priority state ("mool_trikona", "exalted",
        "own_sign", "debilitated", or "neutral").
    sign_index: the sign index used for classification.
    sign_name: English sign name.
    degree_in_sign: degrees within the sign.
    """
    graha: Graha
    states: tuple[str, ...]
    primary: str
    sign_index: int
    sign_name: str
    degree_in_sign: float
    exaltation_strength: float


    @property
    def is_exalted(self) -> bool:
        return "exalted" in self.states

    @property
    def is_debilitated(self) -> bool:
        return "debilitated" in self.states

    @property
    def is_own_sign(self) -> bool:
        return "own_sign" in self.states

    @property
    def is_mool_trikona(self) -> bool:
        return "mool_trikona" in self.states

    @property
    def is_neutral(self) -> bool:
        return len(self.states) == 0


def classify_dignity(
    graha: Graha, sign_index: int, degree_in_sign: float
) -> DignityStatus:
    """Classify a graha's dignity in a given sign and degree.

    Returns a DignityStatus with all applicable states.
    """
    if not 0 <= sign_index <= 11:
        raise ValueError(f"sign_index must be 0-11, got {sign_index}")
    if not 0.0 <= degree_in_sign < 30.0:
        raise ValueError(
            f"degree_in_sign must be in [0, 30), got {degree_in_sign}"
        )

        # Compute exaltation strength
    longitude = sign_index * 30.0 + degree_in_sign
    exalt_sign, exalt_deg = EXALTATION[graha]
    exalt_lon = exalt_sign * 30.0 + exalt_deg
    distance = _circular_distance(longitude, exalt_lon)
    strength = 1.0 - (distance / 180.0)

    states: list[str] = []

    # Exaltation: same sign; the exact degree is informational but does
    # not affect the boolean (a planet anywhere in the exaltation sign
    # is "exalted" in classical usage, with the exact degree indicating
    # the point of maximum strength).
    exalt_sign, _exalt_degree = EXALTATION[graha]
    if sign_index == exalt_sign:
        states.append("exalted")

    debil_sign, _debil_degree = DEBILITATION[graha]
    if sign_index == debil_sign:
        states.append("debilitated")

    if sign_index in OWN_SIGNS[graha]:
        states.append("own_sign")

    mool = MOOL_TRIKONA[graha]
    if mool is not None:
        mool_sign, mool_min, mool_max = mool
        if sign_index == mool_sign and mool_min <= degree_in_sign <= mool_max:
            states.append("mool_trikona")

    # Determine primary
    if not states:
        primary = "neutral"
    else:
        # Pick the highest-priority state present
        primary = max(states, key=lambda s: _STATE_PRIORITY.index(s))

    return DignityStatus(
        graha=graha,
        states=tuple(states),
        primary=primary,
        sign_index=sign_index,
        sign_name=SIGN_NAMES[sign_index],
        degree_in_sign=degree_in_sign,
        exaltation_strength=strength,
    )