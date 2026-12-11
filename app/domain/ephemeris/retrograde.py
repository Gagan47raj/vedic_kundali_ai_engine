"""Retrograde status classification.

A planet is retrograde when its geocentric ecliptic longitude is
decreasing, i.e., speed_longitude < 0. Swiss Ephemeris computes
this speed from the apparent motion of the body.

The threshold is exactly 0.0. No buffer. A planet at station with
speed -0.00001°/day is retrograde by definition. If the frontend
wants to annotate near-station planets, that is a presentation
concern that belongs there, not in this classification.

Rahu and Ketu are always retrograde (both Mean and True nodes).
This is an astronomical fact, not an approximation. The helper
relies on the speed sign rather than special-casing the node,
so a future Swiss Ephemeris change would be caught by tests.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition


# Speed threshold: exactly zero. Any negative speed is retrograde.
# Documented here so changes are auditable.
RETROGRADE_THRESHOLD: float = 0.0


@dataclass(frozen=True)
class RetrogradeStatus:
    """Retrograde classification for a single graha.

    graha: the graha being classified.
    is_retrograde: True if speed_longitude < RETROGRADE_THRESHOLD.
    speed_longitude: the raw speed in degrees/day (negative = retrograde).
    reason: human-readable summary for logs and debugging.
    """

    graha: Graha
    is_retrograde: bool
    speed_longitude: float
    reason: str


def is_retrograde(position: PlanetPosition) -> bool:
    """Return True if the planet's longitude is decreasing.

    Uses RETROGRADE_THRESHOLD (0.0). Negative speed = retrograde.
    """
    return position.speed_longitude < RETROGRADE_THRESHOLD


def classify_retrograde(
    graha: Graha, position: PlanetPosition
) -> RetrogradeStatus:
    """Build a RetrogradeStatus for a graha position.

    The reason string is designed to be read in logs:
    "Mars retrograde: speed -0.1234°/day"
    "Sun direct: speed +0.9856°/day"
    """
    retro = is_retrograde(position)
    direction = "retrograde" if retro else "direct"
    reason = (
        f"{graha.name.title()} {direction}: "
        f"speed {position.speed_longitude:+.4f}°/day"
    )
    return RetrogradeStatus(
        graha=graha,
        is_retrograde=retro,
        speed_longitude=position.speed_longitude,
        reason=reason,
    )


def classify_all_retrograde(
    positions: dict[Graha, PlanetPosition],
) -> dict[Graha, RetrogradeStatus]:
    """Classify retrograde status for all grahas in a positions dict."""
    return {
        graha: classify_retrograde(graha, pos)
        for graha, pos in positions.items()
    }