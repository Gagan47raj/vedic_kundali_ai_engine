"""Ephemeris type definitions and constants.

These wrap Swiss Ephemeris integer constants so the rest of the codebase
never depends on raw swe.* values. If pysweph changes its constant names,
only this file needs updating.
"""

from dataclasses import dataclass
from enum import IntEnum, Enum

class Graha(IntEnum):
    """The nine grahas in Vedic astrology, mapped to Swiss Ephemeris IDs."""
    SUN = 0
    MOON = 1
    MARS = 4
    MERCURY = 2
    JUPITER = 5
    VENUS = 3
    SATURN = 6
    RAHU = 10   # Mean node
    KETU = -1   # Derived, not a Swiss Ephemeris body


class Planet(IntEnum):
    SUN = 0
    MOON = 1
    MERCURY = 2
    VENUS = 3
    MARS = 4
    JUPITER = 5
    SATURN = 6
    MEAN_NODE = 10
    TRUE_NODE = 11


@dataclass(frozen=True)
class PlanetPosition:
    """Raw ecliptic position returned by the ephemeris.

    longitude: degrees 0-360, tropical or sidereal depending on flags.
    latitude: degrees, ecliptic latitude.
    distance: AU (for planets) or Earth radii (for Moon).
    speed_longitude: degrees/day. Negative means retrograde.
    """

    longitude: float
    latitude: float
    distance: float
    speed_longitude: float


@dataclass(frozen=True)
class AscendantResult:
    """Sidereal Ascendant and related angles.

    longitude: sidereal ecliptic longitude of the Ascendant (0-360°).
    sign_index: 0-based zodiac sign index (0=Aries, 1=Taurus, ...).
    degree_in_sign: degrees within the sign (0-30).
    mc_longitude: sidereal Midheaven longitude for reference.
    """
    longitude: float
    sign_index: int
    degree_in_sign: float
    mc_longitude: float

class NodeType(str, Enum):
    """Rahu/Ketu calculation mode."""
    MEAN = "mean"
    TRUE = "true"