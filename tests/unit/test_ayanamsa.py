"""Reference tests for Lahiri ayanamsa at epoch boundaries.

These tests pin the ayanamsa against published values. If they fail,
the ayanamsa model has changed — a critical regression that would
shift every sidereal position in the application.
"""

from datetime import UTC, datetime

import pytest

from app.domain.ephemeris.adapter import (
    _ensure_lahiri_mode,
    julian_day,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.ayanamsa import (
    LAHIRI_REFERENCE_TABLE,
    lahiri_ayanamsa,
    lahiri_ayanamsa_at_datetime,
)


class TestLahiriReferenceTable:
    @pytest.mark.parametrize(
        "label,expected",
        [
            ("1900-01-01", 22.460148),
            ("1950-01-01", 23.155152),
            ("2000-01-01", 23.856752),
            ("2025-01-01", 24.203600),
        ],
    )
    def test_epoch_reference_values(self, label: str, expected: float) -> None:
        """Ayanamsa at each reference epoch must match published values.

        Tolerance 0.01° (36") allows for Swiss Ephemeris version differences
        but rejects wrong-ayanamsa modes (which differ by >1°).
        """
        _ensure_lahiri_mode()
        dt, _ = LAHIRI_REFERENCE_TABLE[label]
        jd = utc_datetime_to_jd(dt.replace(tzinfo=UTC))
        actual = lahiri_ayanamsa(jd)
        assert actual == pytest.approx(expected, abs=0.01), (
            f"Lahiri ayanamsa at {label}: expected {expected}, got {actual}"
        )


class TestAyanamsaAtDatetime:
    def test_test_profile_ayanamsa(self) -> None:
        """Test profile 1999-11-16 18:00 UTC → ayanamsa ≈ 23.85°."""
        dt = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
        aya = lahiri_ayanamsa_at_datetime(dt)
        assert 23.80 < aya < 23.90

    def test_rejects_naive_datetime(self) -> None:
        with pytest.raises(ValueError, match="timezone-aware"):
            lahiri_ayanamsa_at_datetime(datetime(2000, 1, 1, 12, 0, 0))

    def test_rejects_non_utc_datetime(self) -> None:
        from datetime import timedelta, timezone
        dt = datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
        with pytest.raises(ValueError, match="requires a UTC timezone-aware datetime"):
            lahiri_ayanamsa_at_datetime(dt)


class TestAyanamsaMonotonicity:
    def test_increases_over_time(self) -> None:
        """Ayanamsa is monotonically increasing due to precession."""
        _ensure_lahiri_mode()
        epochs = [
            datetime(1900, 1, 1, 0, 0, 0, tzinfo=UTC),
            datetime(1950, 1, 1, 0, 0, 0, tzinfo=UTC),
            datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC),
            datetime(2025, 1, 1, 0, 0, 0, tzinfo=UTC),
        ]
        values = [lahiri_ayanamsa_at_datetime(dt) for dt in epochs]
        assert all(a < b for a, b in zip(values, values[1:])), (
            f"Ayanamsa not monotonic: {values}"
        )

    def test_annual_rate(self) -> None:
        """Ayanamsa increases ~50.29 arcsec/year = ~0.01397°/year."""
        _ensure_lahiri_mode()
        dt1 = datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC)
        dt2 = datetime(2010, 1, 1, 12, 0, 0, tzinfo=UTC)
        delta = lahiri_ayanamsa_at_datetime(dt2) - lahiri_ayanamsa_at_datetime(dt1)
        # 10 years × 0.01397 ≈ 0.1397°. Allow generous range.
        assert 0.13 < delta < 0.15