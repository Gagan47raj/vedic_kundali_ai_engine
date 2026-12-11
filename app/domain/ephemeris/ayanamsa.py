"""Lahiri (Chitrapaksha) ayanamsa — the project's locked convention.

The ayanamsa is the angular difference between the tropical and sidereal
zodiacs. Lahiri ayanamsa is defined so that the star Spica (Chitra) is
fixed at 0° Libra (180° sidereal). This is the most widely used ayanamsa
in Indian astrology and the default for the Vedic Kundali project.

Reference values (Swiss Ephemeris .se1 data, swe.SIDM_LAHIRI):
    1900-01-01 00:00 UT:  22.460148°
    1950-01-01 00:00 UT:  23.155152°
    2000-01-01 12:00 UT:  23.856752°   (J2000.0 epoch)
    2025-01-01 00:00 UT:  24.203600°

The ayanamsa increases by approximately 50.29 arcseconds per year
(about 1° per 72 years) due to precession.

IMPORTANT: This module only *reads* the ayanamsa. It assumes
swe.set_sid_mode(swe.SIDM_LAHIRI) has been called. The adapter's
_ensure_lahiri_mode() handles that. Do not call set_sid_mode here
to avoid two modules fighting over global state.
"""

from datetime import datetime

import swisseph as swe

from app.domain.ephemeris.adapter import utc_datetime_to_jd


# Published Lahiri ayanamsa values for regression testing.
# Tolerance in tests: 0.01° (36 arcseconds), which accommodates
# minor Swiss Ephemeris version differences without allowing
# wrong-ayanamsa results to pass.
LAHIRI_REFERENCE_TABLE: dict[str, tuple[datetime, float]] = {
    "1900-01-01": (datetime(1900, 1, 1, 0, 0, 0), 22.460148),
    "1950-01-01": (datetime(1950, 1, 1, 0, 0, 0), 23.155152),
    "2000-01-01": (datetime(2000, 1, 1, 12, 0, 0), 23.856752),
    "2025-01-01": (datetime(2025, 1, 1, 0, 0, 0), 24.203600),
}


def lahiri_ayanamsa(jd_ut: float) -> float:
    """Return Lahiri ayanamsa in degrees for the given Julian Day (UT).

    Requires that swe.set_sid_mode(swe.SIDM_LAHIRI) has been called
    (the adapter's sidereal functions guarantee this).
    """
    return swe.get_ayanamsa_ut(jd_ut)


def lahiri_ayanamsa_at_datetime(utc_dt: datetime) -> float:
    """Convenience: convert an aware UTC datetime to Lahiri ayanamsa.

    Raises ValueError if utc_dt is naive or not UTC.
    """
    return lahiri_ayanamsa(utc_datetime_to_jd(utc_dt))