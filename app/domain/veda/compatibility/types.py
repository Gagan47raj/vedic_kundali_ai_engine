"""Types for compatibility analysis."""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha


@dataclass(frozen=True)
class CompatibilityProfile:
    """Normalized profile for compatibility analysis.

    name: profile name.
    moon_longitude: the Moon's sidereal longitude.
    moon_nakshatra_index: 0-based nakshatra index.
    moon_nakshatra_name: nakshatra name.
    moon_nakshatra_pada: 1-based pada.
    moon_nakshatra_lord: the nakshatra lord.
    moon_sign_index: 0-based Moon sign index.
    moon_sign_name: Moon sign name.
    moon_sign_lord: the Moon sign lord.
    """
    name: str
    moon_longitude: float
    moon_nakshatra_index: int
    moon_nakshatra_name: str
    moon_nakshatra_pada: int
    moon_nakshatra_lord: str
    moon_sign_index: int
    moon_sign_name: str
    moon_sign_lord: str


@dataclass(frozen=True)
class AshtakootaResult:
    """Ashtakoota scoring for a pair.

    varna: 0-1 points.
    vashya: 0-2 points.
    tara: 0-3 points.
    yoni: 0-4 points.
    graha_maitri: 0-5 points.
    gana: 0-6 points.
    bhakoot: 0-7 points.
    nadi: 0-8 points.
    total: 0-36 points.
    """
    varna: int
    vashya: int
    tara: int
    yoni: int
    graha_maitri: int
    gana: int
    bhakoot: int
    nadi: int
    total: int