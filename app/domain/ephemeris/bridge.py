"""Bridge between the profile layer and the ephemeris calculation engine.

This module is the only place where ProfileResponse meets the ephemeris
adapter. It exists to keep the adapter free of schema dependencies and
to provide a single, tested conversion path from stored birth data to
Julian Day.
"""

from app.domain.ephemeris.adapter import utc_datetime_to_jd
from app.schemas.profile import ProfileResponse


def profile_to_julian_day(profile: ProfileResponse) -> float:
    """Convert a stored Kundali profile to the Julian Day of birth.

    The profile's utc_birth_datetime is already timezone-aware UTC
    (computed by ProfileService during creation/update). This function
    validates that invariant and delegates to the adapter.

    Raises:
        ValueError: If utc_birth_datetime is not UTC-aware.
    """
    return utc_datetime_to_jd(profile.utc_birth_datetime)