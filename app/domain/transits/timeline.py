"""Transit timeline: flat, chronological list of discrete transit events.

Combines ingresses, stations, and natal conjunctions into a single
sorted list for the frontend timeline chart.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domain.charts.d1 import house_for_sign
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.transits.conjunctions import transit_conjunctions_at
from app.domain.transits.ingresses import find_ingresses_in_range
from app.domain.transits.retrograde import find_stations_in_range
from app.domain.veda.sign import SIGN_NAMES, longitude_to_sign


@dataclass(frozen=True)
class TransitTimelineEvent:
    """A single event in the transit timeline.

    event_type: "ingress", "station", or "conjunction".
    event_date: aware UTC datetime of the event.
    graha: the transiting planet.
    description: human-readable summary.
    sign_index: 0-based sign index (for ingress and station).
    sign_name: English sign name.
    house_number: 1-based house (for conjunction, or from transit sign).
    natal_graha: the natal planet (for conjunction events).
    direction: "direct" or "retrograde" (for ingress and station).
    """
    event_type: str
    event_date: datetime
    graha: Graha
    description: str
    sign_index: int
    sign_name: str
    house_number: int
    natal_graha: Graha | None
    direction: str | None


def build_transit_timeline(
    natal_positions: dict[Graha, PlanetPosition],
    natal_ascendant_sign_index: int,
    start_date: datetime,
    end_date: datetime,
    sample_days: int = 1,
    include_ingresses: bool = True,
    include_stations: bool = True,
    include_conjunctions: bool = True,
    config: AstrologyConfig | None = None,
) -> list[TransitTimelineEvent]:
    """Build a flat, chronological transit timeline.

    Combines ingresses, stations, and natal conjunctions into a
    single list, sorted by event_date.

    Args:
        natal_positions: dict of Graha -> PlanetPosition from birth.
        natal_ascendant_sign_index: 0-based sign index of the natal Ascendant.
        start_date: aware UTC datetime of range start.
        end_date: aware UTC datetime of range end.
        sample_days: sampling interval for ingress and station detection.
        include_ingresses: whether to include sign ingresses.
        include_stations: whether to include retrograde/direct stations.
        include_conjunctions: whether to include natal conjunctions.
        config: convention bundle.

    Returns:
        List of TransitTimelineEvent, sorted chronologically.
    """
    events: list[TransitTimelineEvent] = []

    if include_ingresses:
        for graha in Graha:
            if graha == Graha.MOON:
                continue
            ingresses = find_ingresses_in_range(
                graha, start_date, end_date, sample_days, config
            )
            for i in ingresses:
                house = house_for_sign(i.to_sign_index, natal_ascendant_sign_index)
                events.append(TransitTimelineEvent(
                    event_type="ingress",
                    event_date=i.ingress_date,
                    graha=i.graha,
                    description=(
                        f"{i.graha.name.title()} enters {i.to_sign_name} "
                        f"(from {i.from_sign_name})"
                    ),
                    sign_index=i.to_sign_index,
                    sign_name=i.to_sign_name,
                    house_number=house,
                    natal_graha=None,
                    direction=i.direction,
                ))

    if include_stations:
        for graha in Graha:
            if graha in (Graha.SUN, Graha.MOON):
                continue
            stations = find_stations_in_range(
                graha, start_date, end_date, sample_days, config
            )
            for s in stations:
                house = house_for_sign(s.sign_index, natal_ascendant_sign_index)
                events.append(TransitTimelineEvent(
                    event_type="station",
                    event_date=s.station_date,
                    graha=s.graha,
                    description=(
                        f"{s.graha.name.title()} stations "
                        f"{s.station_type} in {s.sign_name}"
                    ),
                    sign_index=s.sign_index,
                    sign_name=s.sign_name,
                    house_number=house,
                    natal_graha=None,
                    direction=s.station_type,
                ))

    if include_conjunctions:
        # Sample conjunctions at the same interval as ingresses
        current = start_date
        while current <= end_date:
            conjunctions = transit_conjunctions_at(
                natal_positions, natal_ascendant_sign_index, current, config
            )
            for c in conjunctions:
                events.append(TransitTimelineEvent(
                    event_type="conjunction",
                    event_date=current,
                    graha=c.transit_graha,
                    description=(
                        f"{c.transit_graha.name.title()} transits over "
                        f"natal {c.natal_graha.name.title()} in {c.sign_name} "
                        f"(House {c.house_number})"
                    ),
                    sign_index=c.sign_index,
                    sign_name=c.sign_name,
                    house_number=c.house_number,
                    natal_graha=c.natal_graha,
                    direction=None,
                ))
            current += timedelta(days=sample_days)

    events.sort(key=lambda e: (e.event_date, e.event_type, e.graha.value))
    return events