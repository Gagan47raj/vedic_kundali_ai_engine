"""Common types for divisional charts."""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha


@dataclass(frozen=True)
class DivisionalPlacement:
    """A graha's placement in a divisional chart.

    source_longitude: the original sidereal longitude.
    source_sign_index: the sign the longitude falls in (D1 sign).
    source_degree: degrees within the source sign.
    divisional_sign_index: the sign in the divisional chart.
    divisional_sign_name: the divisional sign name.
    """
    graha: Graha
    source_longitude: float
    source_sign_index: int
    source_degree: float
    divisional_sign_index: int
    divisional_sign_name: str


@dataclass(frozen=True)
class DivisionalChart:
    """A complete divisional chart.

    chart_type: "D2", "D3", etc.
    division: the divisor (2 for D2, 9 for D9, etc.).
    ascendant_sign_index: the Ascendant's sign in this division.
    ascendant_sign_name: the Ascendant's divisional sign name.
    placements: per-graha placements.
    sign_planets: dict of divisional sign index -> list of grahas.
    """
    chart_type: str
    division: int
    ascendant_sign_index: int
    ascendant_sign_name: str
    placements: dict[Graha, DivisionalPlacement]
    sign_planets: dict[int, tuple[Graha, ...]]