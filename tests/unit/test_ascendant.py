import pytest

from app.domain.ephemeris.adapter import (
    julian_day,
    sidereal_ascendant,
)
from app.domain.ephemeris.types import Graha


TEST_JD = julian_day(1999, 11, 16, 18.0)  # 2451499.25
DELHI_LAT = 28.62137
DELHI_LON = 77.2148


class TestSiderealAscendant:
    def test_ascendant_in_valid_range(self) -> None:
        """Ascendant longitude must be in [0, 360)."""
        result = sidereal_ascendant(TEST_JD, DELHI_LAT, DELHI_LON)
        assert 0.0 <= result.longitude < 360.0

    def test_sign_index_consistent_with_longitude(self) -> None:
        """sign_index and degree_in_sign must reconstruct longitude."""
        result = sidereal_ascendant(TEST_JD, DELHI_LAT, DELHI_LON)
        reconstructed = result.sign_index * 30.0 + result.degree_in_sign
        assert reconstructed == pytest.approx(result.longitude, abs=1e-9)

    def test_ascendant_in_cancer_for_test_profile(self) -> None:
        result = sidereal_ascendant(TEST_JD, DELHI_LAT, DELHI_LON)

        assert 90.0 <= result.longitude < 120.0
        assert result.sign_index == 3
        assert result.degree_in_sign == pytest.approx(
            24.8370267234,
            abs=1e-6,
        )

    def test_mc_longitude_in_valid_range(self) -> None:
        """MC should also be a valid sidereal longitude."""
        result = sidereal_ascendant(TEST_JD, DELHI_LAT, DELHI_LON)
        assert 0.0 <= result.mc_longitude < 360.0

    def test_ascendant_changes_with_time(self) -> None:
        """Ascendant moves ~1° per 4 minutes."""
        jd1 = julian_day(1999, 11, 16, 18.0)
        jd2 = julian_day(1999, 11, 16, 19.0)  # 1 hour later
        result1 = sidereal_ascendant(jd1, DELHI_LAT, DELHI_LON)
        result2 = sidereal_ascendant(jd2, DELHI_LAT, DELHI_LON)
        # In 1 hour, Ascendant moves ~15° (varies by latitude)
        diff = abs((result2.longitude - result1.longitude) % 360.0)
        assert 10.0 < diff < 20.0, (
            f"Ascendant moved {diff}° in 1 hour; expected ~15°"
        )

    def test_invalid_latitude_raises(self) -> None:
        """Latitude outside ±90° must raise RuntimeError."""
        with pytest.raises(RuntimeError, match="house calculation failed"):
            sidereal_ascendant(TEST_JD, 95.0, DELHI_LON)

    def test_southern_hemisphere_works(self) -> None:
        """Ascendant calculation should work for southern latitudes."""
        # Sydney: -33.8688, 151.2093
        result = sidereal_ascendant(TEST_JD, -33.8688, 151.2093)
        assert 0.0 <= result.longitude < 360.0