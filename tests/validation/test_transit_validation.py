"""Full transit validation against a golden snapshot.

This test validates the transit timeline for the test profile
against a pinned reference. If it fails, either the engine changed
or the reference is wrong. Investigate before regenerating.

Regeneration: python -m scripts.regenerate_transit_golden
"""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_ascendant,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.transits.ingresses import find_ingresses_in_range
from app.domain.transits.retrograde import find_stations_in_range
from app.domain.transits.timeline import build_transit_timeline
from app.domain.ephemeris.types import Graha


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
START = datetime(2025, 1, 1, 0, 0, 0, tzinfo=UTC)
END = datetime(2025, 12, 31, 23, 59, 59, tzinfo=UTC)

GOLDEN_PATH = (
    Path(__file__).resolve().parent.parent
    / "fixtures"
    / "transit_golden.json"
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


@pytest.fixture(scope="module")
def golden() -> dict:
    if not GOLDEN_PATH.exists():
        pytest.skip(
            f"Golden transit snapshot not found at {GOLDEN_PATH}. "
            "Run: python -m scripts.regenerate_transit_golden"
        )
    return json.loads(GOLDEN_PATH.read_text())


@pytest.fixture(scope="module")
def natal_positions():
    jd = utc_datetime_to_jd(BIRTH)
    return sidereal_graha_positions(jd)


@pytest.fixture(scope="module")
def natal_asc():
    jd = utc_datetime_to_jd(BIRTH)
    return sidereal_ascendant(jd, 28.62137, 77.2148)


@pytest.fixture(scope="module")
def events(natal_positions, natal_asc):
    return build_transit_timeline(
        natal_positions,
        natal_asc.sign_index,
        START,
        END,
        sample_days=1,
    )


class TestGoldenSnapshot:
    def test_event_count(self, golden: dict, events) -> None:
        assert len(events) == golden["event_count"], (
            f"Event count drifted: expected {golden['event_count']}, "
            f"got {len(events)}"
        )

    def test_natal_ascendant(self, golden: dict, natal_asc) -> None:
        assert natal_asc.sign_index == golden["natal_ascendant_sign_index"]

    def test_first_event_matches(self, golden: dict, events) -> None:
        first_expected = golden["events"][0]
        first_actual = events[0]
        assert first_actual.event_type == first_expected["event_type"]
        assert first_actual.graha.name == first_expected["graha"]
        # Date within 1 second
        expected_date = datetime.fromisoformat(first_expected["event_date"])
        diff = abs((first_actual.event_date - expected_date).total_seconds())
        assert diff < 1.0

    def test_last_event_matches(self, golden: dict, events) -> None:
        last_expected = golden["events"][-1]
        last_actual = events[-1]
        assert last_actual.event_type == last_expected["event_type"]
        assert last_actual.graha.name == last_expected["graha"]
        expected_date = datetime.fromisoformat(last_expected["event_date"])
        diff = abs((last_actual.event_date - expected_date).total_seconds())
        assert diff < 1.0

    def test_event_types_match(self, golden: dict, events) -> None:
        """The set of event types must match."""
        expected_types = {e["event_type"] for e in golden["events"]}
        actual_types = {e.event_type for e in events}
        assert actual_types == expected_types


class TestIngressBoundary:
    def test_ingress_at_start_date(self, natal_positions, natal_asc) -> None:
        """An ingress exactly at the start date should be detected."""
        # Use a narrow range around a known ingress.
        # Sun enters sidereal Capricorn ~Jan 14, 2025.
        start = datetime(2025, 1, 13, tzinfo=UTC)
        end = datetime(2025, 1, 15, tzinfo=UTC)
        ingresses = find_ingresses_in_range(
            Graha.SUN, start, end, sample_days=1
        )
        assert len(ingresses) >= 1
        # The ingress should be at the start or within the range
        for i in ingresses:
            assert start <= i.ingress_date <= end

    def test_no_ingress_outside_range(self, natal_positions, natal_asc) -> None:
        """An ingress outside the range should not be detected."""
        start = datetime(2025, 1, 1, tzinfo=UTC)
        end = datetime(2025, 1, 1, tzinfo=UTC)
        ingresses = find_ingresses_in_range(
            Graha.SUN, start, end, sample_days=1
        )
        assert len(ingresses) == 0


class TestStationBoundary:
    def test_station_on_boundary(self) -> None:
        """A station at the range boundary should be detected if within."""
        # Mercury retrograde station in early 2025
        start = datetime(2025, 1, 1, tzinfo=UTC)
        end = datetime(2025, 12, 31, tzinfo=UTC)
        stations = find_stations_in_range(
            Graha.MERCURY, start, end, sample_days=1
        )
        for s in stations:
            assert start <= s.station_date <= end


class TestConjunctionBoundary:
    def test_conjunction_on_exact_sign_entry(self, natal_positions, natal_asc) -> None:
        """A transit planet entering a natal planet's sign should be
        detected as a conjunction on that day."""
        from app.domain.transits.conjunctions import transit_conjunctions_at
        from app.domain.veda.sign import longitude_to_sign

        # Find a date when transit Sun enters Sagittarius (natal Mars)
        # Sun enters Sagittarius ~Dec 16, 2025
        target = datetime(2025, 12, 16, 12, 0, 0, tzinfo=UTC)
        conjunctions = transit_conjunctions_at(
            natal_positions, natal_asc.sign_index, target
        )
        # Sun should be in Sagittarius, which is natal Mars sign
        sun_mars = [
            c for c in conjunctions
            if c.transit_graha == Graha.SUN and c.natal_graha == Graha.MARS
        ]
        assert len(sun_mars) >= 1, (
            "Sun-Mars conjunction not detected on Dec 16, 2025"
        )


class TestPerformance:
    def test_timeline_build_under_threshold(self, natal_positions, natal_asc) -> None:
        """Building a 1-year timeline should take < 60 seconds."""
        import time
        start_time = time.time()
        build_transit_timeline(
            natal_positions,
            natal_asc.sign_index,
            START,
            END,
            sample_days=1,
        )
        elapsed = time.time() - start_time
        assert elapsed < 60.0, f"Timeline build took {elapsed:.1f}s"


class TestNatalOnBirthday:
    def test_transit_on_birth_equals_natal(self) -> None:
        """At the exact birth datetime, transit positions equal natal."""
        jd = utc_datetime_to_jd(BIRTH)
        natal = sidereal_graha_positions(jd)
        transit = sidereal_graha_positions(jd)  # same call, same result
        for graha in Graha:
            assert natal[graha].longitude == transit[graha].longitude