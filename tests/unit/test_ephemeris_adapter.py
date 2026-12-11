"""Verification tests for the Swiss Ephemeris adapter.

These tests prove the binding is installed, importable, and returns
physically plausible values. They are NOT astrological reference tests;
those come in Phase 3.12 when we compare against Astrodienst.
"""

import math
from pathlib import Path

import pytest

from app.domain.ephemeris.adapter import (
    calc_planet_position,
    calculate_houses,
    configure_ephemeris_path,
    julian_day,
)
from app.domain.ephemeris.types import Planet


# Swiss Ephemeris flag constants (defined here to avoid importing swe in tests)
SEFLG_SWIEPH = 2
SEFLG_SPEED = 256


@pytest.fixture(scope="module", autouse=True)
def setup_ephemeris():
    backend_dir = Path(__file__).resolve().parents[2]
    ephe_dir = backend_dir / "ephe"

    print(f"\nConfiguring Swiss Ephemeris: {ephe_dir}")

    configure_ephemeris_path(str(ephe_dir))
    
class TestJulianDay:
    def test_known_julian_day(self) -> None:
        """2000-01-01 12:00 UTC is JD 2451545.0 (J2000.0 epoch)."""
        jd = julian_day(2000, 1, 1, 12.0)
        assert jd == pytest.approx(2451545.0, abs=1e-6)

    def test_test_profile_julian_day(self) -> None:
        """Test profile: 1999-11-16 18:00 UTC."""
        jd = julian_day(1999, 11, 16, 18.0)
        # Expected JD from independent calculation: 2451499.25
        assert jd == pytest.approx(2451499.25, abs=1e-6)


class TestPlanetPosition:
    def test_sun_position_j2000(self) -> None:
        """Sun on 2000-01-01 12:00 UTC is ~280.5° tropical longitude.

        This is a well-known reference: Sun enters Capricorn around Jan 1.
        Exact value varies by year; this verifies the binding returns a
        plausible number, not a hardcoded expectation.
        """
        jd = julian_day(2000, 1, 1, 12.0)
        pos = calc_planet_position(jd, Planet.SUN, SEFLG_SWIEPH | SEFLG_SPEED)
        # Sun should be in Capricorn (~270-300°)
        assert 270.0 <= pos.longitude <= 300.0
        # Speed should be positive (Sun never retrogrades in geocentric view)
        assert pos.speed_longitude > 0

    def test_moon_speed_plausible(self) -> None:
        """Moon moves roughly 11-15 degrees per day."""
        jd = julian_day(1999, 11, 16, 18.0)
        pos = calc_planet_position(jd, Planet.MOON, SEFLG_SWIEPH | SEFLG_SPEED)
        assert 10.0 <= abs(pos.speed_longitude) <= 16.0


class TestHouses:
    def test_ascendant_plausible(self) -> None:
        """Ascendant for Delhi at a given time should be in a valid range."""
        jd = julian_day(1999, 11, 16, 18.0)
        cusps, ascmc = calculate_houses(jd, 28.62137, 77.2148, b'P')
        # Ascendant is ascmc[0]
        assert 0.0 <= ascmc[0] < 360.0
        # 12 cusps returned
        assert len(cusps) == 12
        # Each cusp valid
        for c in cusps:
            assert 0.0 <= c < 360.0

    def test_whole_sign_system_works(self) -> None:
        """Whole Sign house system (b'W') should not raise."""
        jd = julian_day(1999, 11, 16, 18.0)
        cusps, ascmc = calculate_houses(jd, 28.62137, 77.2148, b'W')
        assert len(cusps) == 12
        assert len(ascmc) >= 2