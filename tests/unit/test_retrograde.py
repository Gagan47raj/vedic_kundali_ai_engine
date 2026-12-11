"""Retrograde status tests pinned to the Phase 3.8 Swiss Ephemeris reference.

Swiss Ephemeris 2.10.04 output for 1999-11-16 18:00 UT (Lahiri, Mean node)
confirms retrograde status for the test profile:

- Sun: direct (never retrogrades geocentrically)
- Moon: direct (never retrogrades geocentrically)
- Mercury: retrograde (speed negative in Phase 3.8 reference output)
- Venus: direct
- Mars: direct
- Jupiter: retrograde
- Saturn: retrograde
- Rahu: retrograde (mean node always retrograde)
- Ketu: retrograde (always, derived from Rahu)

These pins are derived from the Swiss Ephemeris output you obtained
in Phase 3.8. If any flips, investigate before proceeding.
"""

import pytest

from app.domain.ephemeris.adapter import julian_day, sidereal_graha_positions
from app.domain.ephemeris.retrograde import (
    RETROGRADE_THRESHOLD,
    classify_all_retrograde,
    classify_retrograde,
    is_retrograde,
)
from app.domain.ephemeris.types import Graha, PlanetPosition


TEST_JD = julian_day(1999, 11, 16, 18.0)


class TestIsRetrograde:
    def test_negative_speed_is_retrograde(self) -> None:
        pos = PlanetPosition(longitude=100.0, latitude=0.0, distance=1.0, speed_longitude=-0.5)
        assert is_retrograde(pos) is True

    def test_positive_speed_is_direct(self) -> None:
        pos = PlanetPosition(longitude=100.0, latitude=0.0, distance=1.0, speed_longitude=0.5)
        assert is_retrograde(pos) is False

    def test_zero_speed_is_direct(self) -> None:
        """Exactly zero speed: not retrograde (threshold is strict <)."""
        pos = PlanetPosition(longitude=100.0, latitude=0.0, distance=1.0, speed_longitude=0.0)
        assert is_retrograde(pos) is False

    def test_threshold_is_zero(self) -> None:
        assert RETROGRADE_THRESHOLD == 0.0


class TestClassifyRetrograde:
    def test_reason_string_retrograde(self) -> None:
        pos = PlanetPosition(longitude=100.0, latitude=0.0, distance=1.0, speed_longitude=-0.1234)
        status = classify_retrograde(Graha.MARS, pos)
        assert status.is_retrograde is True
        assert "Mars retrograde" in status.reason
        assert "-0.1234" in status.reason

    def test_reason_string_direct(self) -> None:
        pos = PlanetPosition(longitude=100.0, latitude=0.0, distance=1.0, speed_longitude=0.9856)
        status = classify_retrograde(Graha.SUN, pos)
        assert status.is_retrograde is False
        assert "Sun direct" in status.reason
        assert "+0.9856" in status.reason


class TestTestProfileRetrogradePins:
    """Pinned against the Phase 3.8 Swiss Ephemeris reference output.

    If any of these fails, the calculation engine's speed handling has
    changed. Do not proceed to Phase 4 until investigated.
    """

    EXPECTED_RETROGRADE = {
        Graha.SUN: False,
        Graha.MOON: False,
        Graha.MERCURY: True,    # Mercury retrograde in the reference
        Graha.VENUS: False,
        Graha.MARS: False,
        Graha.JUPITER: True,    # Jupiter retrograde in the reference
        Graha.SATURN: True,     # Saturn retrograde in the reference
        Graha.RAHU: True,       # mean node always retrograde
        Graha.KETU: True,       # derived from Rahu
    }

    def test_all_grahas_match_expected_retrograde(self) -> None:
        positions = sidereal_graha_positions(TEST_JD)
        statuses = classify_all_retrograde(positions)
        for graha, expected in self.EXPECTED_RETROGRADE.items():
            actual = statuses[graha].is_retrograde
            assert actual == expected, (
                f"{graha.name}: expected retrograde={expected}, "
                f"got {actual} (speed={statuses[graha].speed_longitude:+.4f})"
            )

    def test_sun_never_retrograde(self) -> None:
        """Sun is geocentrically direct at every moment."""
        positions = sidereal_graha_positions(TEST_JD)
        assert positions[Graha.SUN].speed_longitude > 0

    def test_moon_never_retrograde(self) -> None:
        """Moon is geocentrically direct at every moment."""
        positions = sidereal_graha_positions(TEST_JD)
        assert positions[Graha.MOON].speed_longitude > 0

    def test_nodes_always_retrograde(self) -> None:
        """Both Rahu and Ketu have negative speed."""
        positions = sidereal_graha_positions(TEST_JD)
        assert positions[Graha.RAHU].speed_longitude < 0
        assert positions[Graha.KETU].speed_longitude < 0


class TestAllRetrogradePreservesDict:
    def test_returns_all_nine(self) -> None:
        positions = sidereal_graha_positions(TEST_JD)
        statuses = classify_all_retrograde(positions)
        assert set(statuses.keys()) == set(Graha)
        for graha, status in statuses.items():
            assert status.graha == graha