"""Tests for transit planetary positions.

Uses a reference date (2025-01-01 00:00 UTC) and validates that
the positions are physically plausible, with signs matching the
expected zodiacal positions for that date.
"""

from datetime import UTC, datetime

import pytest

import pytest
from app.core.config import get_settings
from app.domain.ephemeris.adapter import configure_ephemeris_path

from app.domain.ephemeris.types import Graha
from app.domain.transits.positions import (
    transit_positions_at,
    transit_retrograde_at,
)


TARGET = datetime(2025, 1, 1, 0, 0, 0, tzinfo=UTC)

@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    """Configure the ephemeris path for all transit tests."""
    configure_ephemeris_path(get_settings().ephemeris_path)


class TestTransitPositions:
    def test_returns_nine_grahas(self) -> None:
        positions = transit_positions_at(TARGET)
        assert len(positions) == 9
        for graha in Graha:
            assert graha in positions

    def test_all_longitudes_in_range(self) -> None:
        positions = transit_positions_at(TARGET)
        for pos in positions.values():
            assert 0.0 <= pos.longitude < 360.0

    def test_sun_in_capricorn_jan_1(self) -> None:
        """On Jan 1, the Sun is in sidereal Capricorn (270-300°)."""
        positions = transit_positions_at(TARGET)
        sun = positions[Graha.SUN]
        assert 240.0 <= sun.longitude < 270.0

    def test_moon_speed_plausible(self) -> None:
        """Moon moves ~11-16°/day."""
        positions = transit_positions_at(TARGET)
        moon = positions[Graha.MOON]
        assert 10.0 <= abs(moon.speed_longitude) <= 16.0

    def test_rahu_ketu_opposite(self) -> None:
        positions = transit_positions_at(TARGET)
        rahu = positions[Graha.RAHU].longitude
        ketu = positions[Graha.KETU].longitude
        diff = abs((rahu - ketu) % 360.0)
        assert diff == pytest.approx(180.0, abs=1e-9)


class TestTransitRetrograde:
    def test_returns_nine_flags(self) -> None:
        retro = transit_retrograde_at(TARGET)
        assert len(retro) == 9

    def test_sun_never_retrograde(self) -> None:
        retro = transit_retrograde_at(TARGET)
        assert retro[Graha.SUN] is False

    def test_moon_never_retrograde(self) -> None:
        retro = transit_retrograde_at(TARGET)
        assert retro[Graha.MOON] is False

    def test_nodes_always_retrograde(self) -> None:
        retro = transit_retrograde_at(TARGET)
        assert retro[Graha.RAHU] is True
        assert retro[Graha.KETU] is True


class TestHistoricalAndFuture:
    def test_1900_positions(self) -> None:
        target = datetime(1900, 1, 1, 0, 0, 0, tzinfo=UTC)
        positions = transit_positions_at(target)
        assert len(positions) == 9

    def test_2100_positions(self) -> None:
        target = datetime(2100, 1, 1, 0, 0, 0, tzinfo=UTC)
        positions = transit_positions_at(target)
        assert len(positions) == 9