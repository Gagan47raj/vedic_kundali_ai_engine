"""Tests for the transit timeline."""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.transits.timeline import (
    TransitTimelineEvent,
    build_transit_timeline,
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH_JD = utc_datetime_to_jd(
    datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
)
START = datetime(2025, 1, 1, tzinfo=UTC)
END = datetime(2025, 12, 31, tzinfo=UTC)
NATAL_ASC_SIGN = 3  # Cancer


@pytest.fixture(scope="module")
def natal_positions() -> dict[Graha, PlanetPosition]:
    return sidereal_graha_positions(BIRTH_JD)


@pytest.fixture(scope="module")
def timeline(natal_positions) -> list[TransitTimelineEvent]:
    return build_transit_timeline(
        natal_positions, NATAL_ASC_SIGN, START, END, sample_days=1
    )


class TestTimelineStructure:
    def test_has_events(self, timeline) -> None:
        assert len(timeline) > 10  # A full year has many events

    def test_events_sorted_chronologically(self, timeline) -> None:
        for i in range(len(timeline) - 1):
            assert timeline[i].event_date <= timeline[i + 1].event_date

    def test_all_event_types_present(self, timeline) -> None:
        types = {e.event_type for e in timeline}
        assert "ingress" in types
        assert "station" in types
        assert "conjunction" in types

    def test_all_events_have_graha(self, timeline) -> None:
        for e in timeline:
            assert e.graha is not None

    def test_all_events_have_sign(self, timeline) -> None:
        for e in timeline:
            assert 0 <= e.sign_index < 12
            assert e.sign_name

    def test_all_events_have_house(self, timeline) -> None:
        for e in timeline:
            assert 1 <= e.house_number <= 12


class TestEventTypes:
    def test_ingress_events(self, timeline) -> None:
        ingresses = [e for e in timeline if e.event_type == "ingress"]
        assert len(ingresses) > 0
        for e in ingresses:
            assert e.direction in ("direct", "retrograde")

    def test_station_events(self, timeline) -> None:
        stations = [e for e in timeline if e.event_type == "station"]
        assert len(stations) > 0
        for e in stations:
            assert e.direction in ("direct", "retrograde")

    def test_conjunction_events(self, timeline) -> None:
        conjunctions = [e for e in timeline if e.event_type == "conjunction"]
        assert len(conjunctions) > 0
        for e in conjunctions:
            assert e.natal_graha is not None


class TestTimelineConstruction:
    def test_ingresses_only(self, natal_positions) -> None:
        events = build_transit_timeline(
            natal_positions, NATAL_ASC_SIGN, START, END,
            include_ingresses=True,
            include_stations=False,
            include_conjunctions=False,
        )
        assert all(e.event_type == "ingress" for e in events)

    def test_stations_only(self, natal_positions) -> None:
        events = build_transit_timeline(
            natal_positions, NATAL_ASC_SIGN, START, END,
            include_ingresses=False,
            include_stations=True,
            include_conjunctions=False,
        )
        assert all(e.event_type == "station" for e in events)

    def test_conjunctions_only(self, natal_positions) -> None:
        events = build_transit_timeline(
            natal_positions, NATAL_ASC_SIGN, START, END,
            include_ingresses=False,
            include_stations=False,
            include_conjunctions=True,
        )
        assert all(e.event_type == "conjunction" for e in events)


class TestEmptyRange:
    def test_empty_range_no_events(self, natal_positions) -> None:
        """An empty date range should produce no events."""
        events = build_transit_timeline(
            natal_positions, NATAL_ASC_SIGN,
            datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 1, 1, tzinfo=UTC),
            sample_days=1,
        )
        # There may be conjunctions on the single day, but no ingresses
        # or stations (which require a time span)
        ingress_events = [e for e in events if e.event_type == "ingress"]
        station_events = [e for e in events if e.event_type == "station"]
        assert len(ingress_events) == 0
        assert len(station_events) == 0