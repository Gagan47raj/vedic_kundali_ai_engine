"""Zodiac sign mapping from sidereal longitude.

The sidereal zodiac is divided into 12 equal signs of 30° each.
Sign index 0 = Aries, 1 = Taurus, ..., 11 = Pisces.

This module is pure arithmetic. It does not calculate longitudes;
the caller supplies a sidereal longitude from the ephemeris layer.
"""

from dataclasses import dataclass

# Sign width in degrees
SIGN_WIDTH: float = 30.0

# Sign names in order from 0° Aries
SIGN_NAMES: tuple[str, ...] = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)

# Sanskrit names, for future use in the frontend / API responses
SIGN_NAMES_SANSKRIT: tuple[str, ...] = (
    "Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
    "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena",
)

# Ruling planet of each sign (classical Vedic lordship)
SIGN_LORDS: tuple[str, ...] = (
    "Mars",      # Aries
    "Venus",     # Taurus
    "Mercury",   # Gemini
    "Moon",      # Cancer
    "Sun",       # Leo
    "Mercury",   # Virgo
    "Venus",     # Libra
    "Mars",      # Scorpio
    "Jupiter",   # Sagittarius
    "Saturn",    # Capricorn
    "Saturn",    # Aquarius
    "Jupiter",   # Pisces
)


@dataclass(frozen=True)
class SignPlacement:
    """Result of mapping a longitude to a zodiac sign.

    sign_index: 0-based (0 = Aries, 11 = Pisces).
    sign_name: English name.
    sign_name_sanskrit: Sanskrit name.
    degree_in_sign: degrees within the sign (0 to <30).
    longitude: the input longitude, normalized to [0, 360).
    """

    sign_index: int
    sign_name: str
    sign_name_sanskrit: str
    degree_in_sign: float
    longitude: float


def longitude_to_sign(longitude: float) -> SignPlacement:
    """Map a sidereal longitude to its zodiac sign.

    Normalizes the longitude to [0, 360) first. Exact sign boundaries
    (e.g., 30.0°) move to the next sign at 0.0°.
    """
    normalized = longitude % 360.0
    sign_index = int(normalized // SIGN_WIDTH)
    degree_in_sign = normalized - (sign_index * SIGN_WIDTH)

    return SignPlacement(
        sign_index=sign_index,
        sign_name=SIGN_NAMES[sign_index],
        sign_name_sanskrit=SIGN_NAMES_SANSKRIT[sign_index],
        degree_in_sign=degree_in_sign,
        longitude=normalized,
    )


def sign_lord(sign_index: int) -> str:
    """Return the ruling planet of a sign by index (0-11)."""
    if not 0 <= sign_index <= 11:
        raise ValueError(f"sign_index must be 0-11, got {sign_index}")
    return SIGN_LORDS[sign_index]