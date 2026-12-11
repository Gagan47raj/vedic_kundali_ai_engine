"""Panchanga orchestrator — combines all five limbs."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.nakshatra import NakshatraPosition, longitude_to_nakshatra
from app.domain.veda.panchanga.karana import KaranaResult, compute_karana
from app.domain.veda.panchanga.tithi import TithiResult, compute_tithi
from app.domain.veda.panchanga.vara import VaraResult, compute_vara
from app.domain.veda.panchanga.yoga import YogaResult, compute_yoga


@dataclass(frozen=True)
class PanchangaResult:
    """Complete Panchanga for a moment.

    tithi: lunar day.
    nakshatra: lunar mansion.
    yoga: Sun-Moon sum Yoga.
    karana: half-tithi.
    vara: weekday.
    """
    tithi: TithiResult
    nakshatra: NakshatraPosition
    yoga: YogaResult
    karana: KaranaResult
    vara: VaraResult


def compute_panchanga(
    sun_longitude: float,
    moon_longitude: float,
    dt: datetime,
) -> PanchangaResult:
    """Compute Panchanga for a moment.

    Args:
        sun_longitude: the Sun's sidereal longitude.
        moon_longitude: the Moon's sidereal longitude.
        dt: the datetime (for Vara).

    Returns:
        PanchangaResult with all five limbs.
    """
    return PanchangaResult(
        tithi=compute_tithi(sun_longitude, moon_longitude),
        nakshatra=longitude_to_nakshatra(moon_longitude),
        yoga=compute_yoga(sun_longitude, moon_longitude),
        karana=compute_karana(sun_longitude, moon_longitude),
        vara=compute_vara(dt),
    )