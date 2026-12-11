"""Planetary combustion (astangata) classification.

A planet is combust when it is too close to the Sun in longitude,
making it invisible and astrologically weakened. The orb varies by
planet and by retrograde status.

Classical Parashari orbs (in degrees from the Sun):
- Moon: 12° (Moon never retrogrades)
- Mars: 17° (same for retrograde in this implementation)
- Mercury: 14° direct, 12° retrograde
- Jupiter: 11° (same for retrograde)
- Venus: 10° direct, 8° retrograde
- Saturn: 15° (same for retrograde)
- Rahu/Ketu: not combust in classical Parashari

Boundary convention: strict less-than. A planet at exactly the orb
distance is NOT combust. Tested explicitly.

The Sun itself cannot be combust. Nodes cannot be combust.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha


# Combustion orbs: graha -> (direct_orb, retrograde_orb)
# retrograde_orb is None when the planet never retrogrades or when
# the classical rule does not differentiate. For those planets,
# direct_orb is used regardless of retrograde status.
COMBUSTION_ORBS: dict[Graha, tuple[float, float | None]] = {
    Graha.SUN: (0.0, None),          # never combust
    Graha.MOON: (12.0, None),        # Moon never retrogrades
    Graha.MARS: (17.0, None),        # not differentiated
    Graha.MERCURY: (14.0, 12.0),     # direct 14°, retro 12°
    Graha.JUPITER: (11.0, None),     # not differentiated
    Graha.VENUS: (10.0, 8.0),        # direct 10°, retro 8°
    Graha.SATURN: (15.0, None),      # not differentiated
    Graha.RAHU: (0.0, None),         # nodes not combust
    Graha.KETU: (0.0, None),         # nodes not combust
}


@dataclass(frozen=True)
class CombustionStatus:
    """Combustion classification for a single graha.

    graha: the planet being classified.
    is_combust: True if within the applicable orb.
    separation: angular distance from the Sun in [0, 180].
    orb: the applicable orb for this planet and retrograde status.
    reason: human-readable summary.
    """
    graha: Graha
    is_combust: bool
    separation: float
    orb: float
    reason: str


def _circular_distance(a: float, b: float) -> float:
    """Shortest angular distance between two longitudes, in [0, 180]."""
    diff = abs(a - b) % 360.0
    return min(diff, 360.0 - diff)


def _orb_for(graha: Graha, is_retrograde: bool) -> float:
    """Return the applicable combustion orb for a graha.

    Returns 0.0 for planets that are never combust (Sun, nodes).
    """
    direct_orb, retro_orb = COMBUSTION_ORBS[graha]
    if retro_orb is not None and is_retrograde:
        return retro_orb
    return direct_orb


def classify_combustion(
    graha: Graha,
    longitude: float,
    sun_longitude: float,
    is_retrograde: bool,
) -> CombustionStatus:
    """Classify a graha's combustion status.

    Args:
        graha: the planet being classified.
        longitude: the planet's sidereal longitude.
        sun_longitude: the Sun's sidereal longitude.
        is_retrograde: whether the planet is retrograde.

    Returns:
        CombustionStatus with boolean, separation, orb, and reason.
    """
    if graha == Graha.SUN:
        return CombustionStatus(
            graha=graha,
            is_combust=False,
            separation=0.0,
            orb=0.0,
            reason="Sun is the combusting body, not subject to combustion.",
        )

    if graha in (Graha.RAHU, Graha.KETU):
        return CombustionStatus(
            graha=graha,
            is_combust=False,
            separation=_circular_distance(longitude, sun_longitude),
            orb=0.0,
            reason=f"{graha.name.title()} is a node; nodes are not subject to combustion.",
        )

    separation = _circular_distance(longitude, sun_longitude)
    orb = _orb_for(graha, is_retrograde)
    is_combust = separation < orb
    direction = "retrograde" if is_retrograde else "direct"

    if is_combust:
        reason = (
            f"{graha.name.title()} combust ({direction}): "
            f"{separation:.2f}° from Sun, within {orb:.0f}° orb"
        )
    else:
        reason = (
            f"{graha.name.title()} not combust ({direction}): "
            f"{separation:.2f}° from Sun, outside {orb:.0f}° orb"
        )

    return CombustionStatus(
        graha=graha,
        is_combust=is_combust,
        separation=separation,
        orb=orb,
        reason=reason,
    )