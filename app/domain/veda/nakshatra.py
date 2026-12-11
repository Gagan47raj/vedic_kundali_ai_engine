"""Nakshatra and Pada mapping from sidereal longitude.

The sidereal zodiac is divided into 27 equal nakshatras of 13°20′ each,
and each nakshatra into 4 padas of 3°20′ each. This module maps a
longitude in [0, 360) to its nakshatra and pada.

No ephemeris dependency. Pure arithmetic. The caller supplies the
sidereal longitude; this module never calculates one.

Reference: 360° / 27 = 13.3333…°, 13.3333…° / 4 = 3.3333…°
"""

from dataclasses import dataclass

# Nakshatra width: 360 / 27 = 13.3333... degrees
NAKSHATRA_WIDTH: float = 360.0 / 27.0

# Pada width: 13.3333... / 4 = 3.3333... degrees
PADA_WIDTH: float = NAKSHATRA_WIDTH / 4.0

# The 27 nakshatras in order, starting from 0° Aries.
NAKSHATRA_NAMES: tuple[str, ...] = (
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira",
    "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha",
    "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra",
    "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula",
    "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta",
    "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
)

# Vimshottari lords for each nakshatra, in order.
# This is used in Phase 6 (Dasha), not here, but co-located for reference.
NAKSHATRA_LORDS: tuple[str, ...] = (
    "Ketu", "Venus", "Sun", "Moon", "Mars",
    "Rahu", "Jupiter", "Saturn", "Mercury",
    "Ketu", "Venus", "Sun", "Moon", "Mars",
    "Rahu", "Jupiter", "Saturn", "Mercury",
    "Ketu", "Venus", "Sun", "Moon", "Mars",
    "Rahu", "Jupiter", "Saturn", "Mercury",
)


@dataclass(frozen=True)
class NakshatraPosition:
    """Result of mapping a longitude to nakshatra and pada.

    nakshatra_index: 0-based (0 = Ashwini, 22 = Dhanishta).
    nakshatra_name: human-readable name.
    pada: 1-based (1, 2, 3, or 4).
    lord: Vimshottari ruling planet.
    degree_in_nakshatra: degrees elapsed within the nakshatra (0 to 13.3333).
    longitude: the input longitude, normalized to [0, 360).
    """

    nakshatra_index: int
    nakshatra_name: str
    pada: int
    lord: str
    degree_in_nakshatra: float
    longitude: float


def longitude_to_nakshatra(longitude: float) -> NakshatraPosition:
    """Map a sidereal longitude to nakshatra and pada.

    The longitude is normalized to [0, 360) first. Negative values and
    values >= 360 are handled by modulo arithmetic.
    """
    # Normalize to [0, 360)
    normalized = longitude % 360.0

    # Nakshatra index: 0-based
    nakshatra_index = int(normalized / NAKSHATRA_WIDTH)

    # Degree within the nakshatra
    degree_in_nakshatra = normalized - (nakshatra_index * NAKSHATRA_WIDTH)

    # Pada: 1-based, 1 through 4
    pada = int(degree_in_nakshatra / PADA_WIDTH) + 1

    return NakshatraPosition(
        nakshatra_index=nakshatra_index,
        nakshatra_name=NAKSHATRA_NAMES[nakshatra_index],
        pada=pada,
        lord=NAKSHATRA_LORDS[nakshatra_index],
        degree_in_nakshatra=degree_in_nakshatra,
        longitude=normalized,
    )