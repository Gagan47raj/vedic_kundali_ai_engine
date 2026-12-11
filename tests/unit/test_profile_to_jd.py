"""End-to-end test: ProfileResponse → Julian Day.

Verifies that the Phase 2 UTC conversion and the Phase 3.3 JD conversion
compose correctly for the project's canonical test profile.
"""

from datetime import UTC, date, datetime, time

import pytest

from app.domain.ephemeris.bridge import profile_to_julian_day
from app.schemas.profile import ProfileResponse


def _make_test_profile(
    utc_dt: datetime | None = None,
) -> ProfileResponse:
    """Build a ProfileResponse for the canonical test profile.

    Default UTC datetime is 1999-11-16T18:00:00+00:00, which is the
    correct conversion of 1999-11-16 23:30 Asia/Kolkata.
    """
    if utc_dt is None:
        utc_dt = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)

    return ProfileResponse(
        id="prof_test",
        user_id="usr_test",
        name="Gagan",
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30, 0),
        place_of_birth="Delhi, India",
        latitude=28.62137,
        longitude=77.2148,
        timezone="Asia/Kolkata",
        utc_birth_datetime=utc_dt,
        is_primary=True,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


class TestProfileToJulianDay:
    def test_test_profile_returns_expected_jd(self) -> None:
        """Canonical test profile must yield JD 2451499.25."""
        profile = _make_test_profile()
        jd = profile_to_julian_day(profile)
        assert jd == pytest.approx(2451499.25, abs=1e-9)

    def test_midnight_profile(self) -> None:
        """Profile with UTC midnight should yield integer+0.5 JD."""
        utc_dt = datetime(2024, 3, 15, 0, 0, 0, tzinfo=UTC)
        profile = _make_test_profile(utc_dt=utc_dt)
        jd = profile_to_julian_day(profile)
        # Midnight is 0.5 days after the previous noon (JD boundary)
        fractional = jd - int(jd)
        assert fractional == pytest.approx(0.5, abs=1e-9)

    def test_rejects_naive_utc_datetime(self) -> None:
        """A ProfileResponse with naive utc_birth_datetime must fail.

        This scenario should never occur if Phase 2 validation is intact,
        but the bridge enforces the invariant defensively.
        """
        profile = _make_test_profile()
        # Bypass Pydantic validation to simulate corrupted data
        object.__setattr__(
            profile, "utc_birth_datetime", datetime(1999, 11, 16, 18, 0, 0)
        )
        with pytest.raises(ValueError, match="timezone-aware"):
            profile_to_julian_day(profile)