"""Retrograde and direct motion tracking for transit planets.

Detects:
- Retrograde/direct status at a single datetime (delegated to Phase 7.1).
- Station dates within a date range (speed sign change).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha
from app.domain.transits.positions import transit_positions_at
from app.domain.veda.sign import longitude_to_sign


@dataclass(frozen=True)
class RetrogradeStationReport:
    """A station (speed sign change) for a planet.

    graha: the planet.
    station_date: the date when the station occurs (approximate to
        the sampling interval).
    station_type: "retrograde" (direct -> retrograde) or
        "direct" (retrograde -> direct).
    sign_index: 0-based sign index at the station date.
    sign_name: English sign name.
    """
    graha: Graha
    station_date: datetime
    station_type: str
    sign_index: int
    sign_name: str


def find_stations_in_range(
    graha: Graha,
    start_date: datetime,
    end_date: datetime,
    sample_days: int = 1,
    config: AstrologyConfig | None = None,
) -> list[RetrogradeStationReport]:
    """Find all stations for a graha within a date range.

    Samples the graha's speed_longitude at regular intervals and
    detects sign changes. The station date is reported at the sample
    where the sign change is detected, not interpolated.

    Args:
        graha: the planet to track.
        start_date: aware UTC datetime of range start.
        end_date: aware UTC datetime of range end.
        sample_days: sampling interval in days. Default 1.
        config: convention bundle. If None, uses the project default.

    Returns:
        List of RetrogradeStationReport, sorted chronologically.
    """
    if graha in (Graha.SUN, Graha.MOON):
        return []  # Sun and Moon never retrograde

    reports: list[RetrogradeStationReport] = []
    prev_speed: float | None = None
    current = start_date

    while current <= end_date:
        positions = transit_positions_at(current, config)
        speed = positions[graha].speed_longitude

        if prev_speed is not None and prev_speed * speed < 0:
            # Sign change: station detected
            station_type = "retrograde" if speed < 0 else "direct"
            sign = longitude_to_sign(positions[graha].longitude)
            reports.append(RetrogradeStationReport(
                graha=graha,
                station_date=current,
                station_type=station_type,
                sign_index=sign.sign_index,
                sign_name=sign.sign_name,
            ))

        prev_speed = speed
        current += timedelta(days=sample_days)

    return reports


def find_all_stations_in_range(
    start_date: datetime,
    end_date: datetime,
    sample_days: int = 1,
    config: AstrologyConfig | None = None,
) -> list[RetrogradeStationReport]:
    """Find all stations for all retrograde-capable planets.

    Excludes Sun and Moon (never retrograde).
    """
    all_stations: list[RetrogradeStationReport] = []
    for graha in Graha:
        if graha in (Graha.SUN, Graha.MOON):
            continue
        stations = find_stations_in_range(
            graha, start_date, end_date, sample_days, config
        )
        all_stations.extend(stations)
    all_stations.sort(key=lambda s: (s.station_date, s.graha.value))
    return all_stations