"""Tests for retrograde status and station detection.

Verifies:
- Retrograde status at a datetime (delegated to Phase 7.1)
- Station detection in a date range
"""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import configure_ephemeris_path
from app.domain.ephemeris.types import Graha
from app.domain.transits.retrograde import (
    RetrogradeStationReport,
    find_stations_in_range,
)
from app.domain.transits.positions import transit_retrograde_at


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


TARGET = datetime(2025, 1, 1, 0, 0, 0, tzinfo=UTC)


class TestRetrogradeStatus:
    def test_mercury_status(self) -> None:
        status = transit_retrograde_at(TARGET)
        assert isinstance(status[Graha.MERCURY], bool)

    def test_sun_never_retrograde(self) -> None:
        status = transit_retrograde_at(TARGET)
        assert status[Graha.SUN] is False

    def test_moon_never_retrograde(self) -> None:
        status = transit_retrograde_at(TARGET)
        assert status[Graha.MOON] is False

    def test_nodes_always_retrograde(self) -> None:
        status = transit_retrograde_at(TARGET)
        assert status[Graha.RAHU] is True
        assert status[Graha.KETU] is True


class TestStationDetection:
    def test_sun_has_no_stations(self) -> None:
        stations = find_stations_in_range(
            Graha.SUN,
            datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 12, 31, tzinfo=UTC),
        )
        assert len(stations) == 0

    def test_moon_has_no_stations(self) -> None:
        stations = find_stations_in_range(
            Graha.MOON,
            datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 12, 31, tzinfo=UTC),
        )
        assert len(stations) == 0

    def test_mercury_has_stations_in_2025(self) -> None:
        """Mercury retrogrades ~3-4 times per year."""
        stations = find_stations_in_range(
            Graha.MERCURY,
            datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 12, 31, tzinfo=UTC),
        )
        # Mercury typically has 3-4 retrograde periods, each with
        # a retrograde station and a direct station. So 6-8 total.
        assert 4 <= len(stations) <= 10

    def test_saturn_has_stations_in_2025(self) -> None:
        """Saturn retrogrades once per year."""
        stations = find_stations_in_range(
            Graha.SATURN,
            datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 12, 31, tzinfo=UTC),
        )
        # Saturn has one retrograde period per year: 2 stations.
        assert len(stations) == 2

    def test_station_types_alternate(self) -> None:
        """For a single planet, station types must alternate."""
        stations = find_stations_in_range(
            Graha.MERCURY,
            datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 12, 31, tzinfo=UTC),
        )
        for i in range(len(stations) - 1):
            assert stations[i].station_type != stations[i + 1].station_type

    def test_stations_chronological(self) -> None:
        stations = find_stations_in_range(
            Graha.MERCURY,
            datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 12, 31, tzinfo=UTC),
        )
        for i in range(len(stations) - 1):
            assert stations[i].station_date <= stations[i + 1].station_date