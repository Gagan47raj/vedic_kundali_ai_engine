"""Transit planetary positions for an arbitrary date.

This module wraps the Phase 3 ephemeris adapter for transit
calculations. It takes a target datetime and returns sidereal
positions for all nine grahas, plus the transit Ascendant if
location is provided.

No natal chart comparison here. That comes in later sub-phases.
"""

from datetime import datetime

from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.adapter import (
    sidereal_ascendant,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.retrograde import classify_all_retrograde
from app.domain.ephemeris.types import (
    AscendantResult,
    Graha,
    PlanetPosition,
)


def transit_positions_at(
    target_datetime: datetime,
    config: AstrologyConfig | None = None,
) -> dict[Graha, PlanetPosition]:
    """Calculate sidereal positions for all nine grahas at a target datetime.

    Args:
        target_datetime: aware UTC datetime of the transit moment.
        config: convention bundle. If None, uses the project default.

    Returns:
        Dict of Graha -> PlanetPosition, with sidereal longitudes.
    """
    jd = utc_datetime_to_jd(target_datetime)
    return sidereal_graha_positions(jd, config)


def transit_ascendant_at(
    target_datetime: datetime,
    latitude: float,
    longitude: float,
) -> AscendantResult:
    """Calculate the sidereal Ascendant at a target datetime and location.

    Args:
        target_datetime: aware UTC datetime of the transit moment.
        latitude: geographic latitude in degrees.
        longitude: geographic longitude in degrees.

    Returns:
        AscendantResult with sidereal Ascendant longitude.
    """
    jd = utc_datetime_to_jd(target_datetime)
    return sidereal_ascendant(jd, latitude, longitude)


def transit_retrograde_at(
    target_datetime: datetime,
    config: AstrologyConfig | None = None,
) -> dict[Graha, bool]:
    """Return retrograde status for all nine grahas at a target datetime."""
    positions = transit_positions_at(target_datetime, config)
    return {
        graha: status.is_retrograde
        for graha, status in classify_all_retrograde(positions).items()
    }