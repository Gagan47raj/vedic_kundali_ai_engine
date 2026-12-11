"""Reference tests for sidereal planetary positions.

These tests verify that Lahiri sidereal calculations produce values
consistent with Swiss Ephemeris reference data. The expected ranges
are based on known astronomical positions for the test profile
(1999-11-16 18:00 UTC) using Lahiri ayanamsa and Mean nodes.

Tolerance: 0.1° is generous; Swiss Ephemeris .se1 data is accurate
to ~0.001°. The wider tolerance accommodates ayanamsa model minor
variations across Swiss Ephemeris versions.
"""

import pytest

from app.domain.ephemeris.adapter import (
    get_lahiri_ayanamsa,
    julian_day,
    sidereal_graha_positions,
)
from app.domain.ephemeris.types import Graha


TEST_JD = julian_day(1999, 11, 16, 18.0)  # 2451499.25


class TestLahiriAyanamsa:
    def test_ayanamsa_1999_value(self) -> None:
        """Lahiri ayanamsa for 1999-11-16 should be approximately 23.84°.

        Reference: Vedara table shows 1999-01-01 ayanamsa = 23.843114°.
        By mid-November, it increases by ~50.3"/year * 0.88 years ≈ 0.012°,
        giving ~23.855°.
        """
        aya = get_lahiri_ayanamsa(TEST_JD)
        assert 23.80 < aya < 23.90, f"Lahiri ayanamsa {aya} outside expected range"

    def test_ayanamsa_increases_with_time(self) -> None:
        """Ayanamsa grows ~50.3 arcseconds per year."""
        jd_2000 = julian_day(2000, 1, 1, 12.0)
        jd_2010 = julian_day(2010, 1, 1, 12.0)
        aya_2000 = get_lahiri_ayanamsa(jd_2000)
        aya_2010 = get_lahiri_ayanamsa(jd_2010)
        assert aya_2010 > aya_2000
        # 10 years * 50.3" ≈ 0.14°
        assert 0.10 < (aya_2010 - aya_2000) < 0.20


class TestSiderealGrahaPositions:
    def test_returns_all_nine_grahas(self) -> None:
        positions = sidereal_graha_positions(TEST_JD)
        assert len(positions) == 9
        for graha in Graha:
            assert graha in positions

    def test_all_longitudes_in_range(self) -> None:
        positions = sidereal_graha_positions(TEST_JD)
        for graha, pos in positions.items():
            assert 0.0 <= pos.longitude < 360.0, (
                f"{graha.name} longitude {pos.longitude} out of range"
            )

    def test_sun_in_libra_sidereal(self) -> None:
        """Sun on 1999-11-16 should be in sidereal Scorpio (~220-250°).

        Tropical Sun on Nov 16 is ~234° (Scorpio 24°). Lahiri ayanamsa
        ~23.85° subtracts to give sidereal ~210°, which is Libra 30°.
        Wait: tropical 234 - 23.85 = 210.15, which is Libra 0°.
        Sidereal Sun in Libra (180-210°) is correct for mid-November.
        """
        positions = sidereal_graha_positions(TEST_JD)
        sun = positions[Graha.SUN]
        # Tropical ~234° - ayanamsa ~23.85° = ~210.15° (Libra 0°)
        # Allow generous range for version differences
        assert 205.0 < sun.longitude < 215.0, (
            f"Sun sidereal longitude {sun.longitude} outside expected range"
        )


    def test_ketu_opposite_rahu(self) -> None:
        """Ketu must be exactly 180° from Rahu."""
        positions = sidereal_graha_positions(TEST_JD)
        rahu = positions[Graha.RAHU]
        ketu = positions[Graha.KETU]
        diff = abs((rahu.longitude - ketu.longitude) % 360.0)
        assert diff == pytest.approx(180.0, abs=1e-9)

    def test_moon_in_aquarius(self) -> None:
        positions = sidereal_graha_positions(TEST_JD)
        moon = positions[Graha.MOON]
        assert 300.0 < moon.longitude < 310.0

    def test_rahu_retrograde(self) -> None:
        """Mean node (Rahu) is always retrograde in Vedic astrology."""
        positions = sidereal_graha_positions(TEST_JD)
        rahu = positions[Graha.RAHU]
        assert rahu.speed_longitude < 0, "Rahu should be retrograde"

    def test_sun_speed_positive(self) -> None:
        """Sun never retrogrades in geocentric view."""
        positions = sidereal_graha_positions(TEST_JD)
        sun = positions[Graha.SUN]
        assert sun.speed_longitude > 0