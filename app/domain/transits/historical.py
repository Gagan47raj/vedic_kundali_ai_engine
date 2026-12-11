"""Historical and future transit summary.

Builds a daily (or N-day) summary of transit signs and houses for
a date range. Uses the transit cache to avoid redundant ephemeris
calls.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domain.charts.d1 import house_for_sign
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha
from app.domain.transits.cache import TransitCache
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign


@dataclass(frozen=True)
class HistoricalTransitDay:
    """One day in a historical/future transit summary.

    date: the datetime of this summary (at 00:00 UTC of the day).
    signs: dict of Graha -> sign index.
    houses: dict of Graha -> house number (from natal Ascendant).
    retrogrades: dict of Graha -> bool.
    """
    date: datetime
    signs: dict[Graha, int]
    houses: dict[Graha, int]
    retrogrades: dict[Graha, bool]


def build_historical_summary(
    start_date: datetime,
    end_date: datetime,
    natal_ascendant_sign_index: int,
    step_days: int = 1,
    config: AstrologyConfig | None = None,
    cache: TransitCache | None = None,
) -> list[HistoricalTransitDay]:
    """Build a daily (or N-day) transit summary for a date range.

    Args:
        start_date: aware UTC datetime of range start.
        end_date: aware UTC datetime of range end.
        natal_ascendant_sign_index: 0-based sign index of the natal Ascendant.
        step_days: sampling interval in days. Default 1.
        config: convention bundle.
        cache: optional TransitCache. If provided, uses it for lookups.

    Returns:
        List of HistoricalTransitDay, one per sampled date.
    """
    if config is None:
        config = AstrologyConfig()

    days: list[HistoricalTransitDay] = []
    current = start_date

    while current <= end_date:
        if cache is not None:
            positions = cache.get_positions(current, config)
            retrogrades = cache.get_retrogrades(current, config)
        else:
            from app.domain.transits.positions import (
                transit_positions_at,
                transit_retrograde_at,
            )
            positions = transit_positions_at(current, config)
            retrogrades = transit_retrograde_at(current, config)

        signs: dict[Graha, int] = {}
        houses: dict[Graha, int] = {}
        for graha in Graha:
            sign = longitude_to_sign(positions[graha].longitude)
            signs[graha] = sign.sign_index
            houses[graha] = house_for_sign(
                sign.sign_index, natal_ascendant_sign_index
            )

        days.append(HistoricalTransitDay(
            date=current,
            signs=signs,
            houses=houses,
            retrogrades=retrogrades,
        ))
        current += timedelta(days=step_days)

    return days