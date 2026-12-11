"""Tests for datetime-based Julian Day conversion.

Reference values:
- J2000.0 epoch: 2000-01-01 12:00 UTC = JD 2451545.0
- Test profile: 1999-11-16 18:00 UTC = JD 2451499.25
"""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.domain.ephemeris.adapter import (
    jd_to_utc_datetime,
    utc_datetime_to_jd,
)


class TestUtcDatetimeToJd:
    def test_j2000_epoch(self) -> None:
        """J2000.0 is exactly 2000-01-01 12:00 UTC = JD 2451545.0."""
        dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC)
        jd = utc_datetime_to_jd(dt)
        assert jd == pytest.approx(2451545.0, abs=1e-9)

    def test_test_profile(self) -> None:
        """Test profile: 1999-11-16 18:00 UTC = JD 2451499.25."""
        dt = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
        jd = utc_datetime_to_jd(dt)
        assert jd == pytest.approx(2451499.25, abs=1e-9)

    def test_midnight(self) -> None:
        """Midnight UTC should have .0 fractional day."""
        dt = datetime(2024, 3, 15, 0, 0, 0, tzinfo=UTC)
        jd = utc_datetime_to_jd(dt)
        # Fractional part should be 0.0 (within float tolerance)
        fractional = jd - int(jd)
        assert fractional == pytest.approx(0.5, abs=1e-9)

    def test_fractional_hour(self) -> None:
        """18:30 UTC should add 0.5/24 to the JD."""
        dt_1800 = datetime(2024, 6, 1, 18, 0, 0, tzinfo=UTC)
        dt_1830 = datetime(2024, 6, 1, 18, 30, 0, tzinfo=UTC)
        jd_1800 = utc_datetime_to_jd(dt_1800)
        jd_1830 = utc_datetime_to_jd(dt_1830)
        assert jd_1830 - jd_1800 == pytest.approx(0.5 / 24.0, abs=1e-9)

    def test_rejects_naive_datetime(self) -> None:
        dt = datetime(1999, 11, 16, 18, 0, 0)  # no tzinfo
        with pytest.raises(ValueError, match="timezone-aware"):
            utc_datetime_to_jd(dt)

    def test_rejects_non_utc_timezone(self) -> None:
        dt = datetime(1999, 11, 16, 23, 30, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
        with pytest.raises(ValueError, match="requires a UTC timezone-aware datetime"):
            utc_datetime_to_jd(dt)


class TestJdToUtcDatetime:
    def test_j2000_epoch_roundtrip(self) -> None:
        dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC)
        jd = utc_datetime_to_jd(dt)
        recovered = jd_to_utc_datetime(jd)
        assert recovered == dt

    def test_test_profile_roundtrip(self) -> None:
        dt = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
        jd = utc_datetime_to_jd(dt)
        recovered = jd_to_utc_datetime(jd)
        assert recovered == dt

    def test_roundtrip_with_seconds(self) -> None:
        dt = datetime(2024, 7, 4, 9, 15, 30, tzinfo=UTC)
        jd = utc_datetime_to_jd(dt)
        recovered = jd_to_utc_datetime(jd)
        # Allow 1-second tolerance for float precision in JD
        assert abs((recovered - dt).total_seconds()) < 1.0