"""D1 chart data structures.

The chart is composed of primitives and dataclasses of primitives.
No ephemeris dependency. The chart is built from Phase 4.1/4.2 output
and can be serialized to JSON without further calculation.
"""

from dataclasses import dataclass, field

from app.domain.ephemeris.types import Graha
from app.domain.veda.dignity import DignityStatus
from app.domain.veda.combustion import CombustionStatus



@dataclass(frozen=True)
class AscendantInfo:
    """Ascendant placement in the D1 chart."""
    longitude: float
    sign_index: int
    sign_name: str
    degree_in_sign: float


@dataclass(frozen=True)
class PlanetInChart:
    """A graha's complete placement in the D1 chart."""
    graha: Graha
    longitude: float
    sign_index: int
    sign_name: str
    degree_in_sign: float
    house_number: int
    nakshatra_name: str
    pada: int
    is_retrograde: bool
    dignity: DignityStatus
    combustion: CombustionStatus


@dataclass(frozen=True)
class HouseInfo:
    """A house in the D1 chart, Whole Sign system.

    Planets are referenced by graha name to avoid duplicating
    PlanetInChart objects. The chart's `planets` dict is the
    single source of truth for planet data.
    """
    house_number: int
    sign_index: int
    sign_name: str
    planets: tuple[Graha, ...] = ()
    house_lord: str = ""



@dataclass(frozen=True)
class SignInfo:
    """A sign in the D1 chart, with its occupying planets.

    Same convention as HouseInfo: planets by reference.
    """
    sign_index: int
    sign_name: str
    planets: tuple[Graha, ...] = ()


@dataclass(frozen=True)
class Conjunction:
    """Two or more grahas in the same sign (Whole Sign conjunction).

    sign_index: 0-based sign index of the shared sign.
    sign_name: English sign name.
    house_number: the house this sign occupies in the chart.
    planets: tuple of grahas in the sign, sorted by Graha enum value.
    is_stellium: True if 3 or more planets are present.
    """
    sign_index: int
    sign_name: str
    house_number: int
    planets: tuple[Graha, ...]
    is_stellium: bool

@dataclass(frozen=True)
class Aspect:
    """A directional Vedic aspect from one planet to a house.

    aspecting_planet: the graha exerting the aspect.
    aspect_type: the ordinal aspect (e.g., "7th", "4th", "8th").
    aspected_house: 1-based house number being aspected.
    aspected_sign_index: 0-based sign index of the aspected house.
    aspected_sign_name: English sign name.
    aspected_planets: grahas in the aspected house (may be empty).
    """
    aspecting_planet: Graha
    aspect_type: str
    aspected_house: int
    aspected_sign_index: int
    aspected_sign_name: str
    aspected_planets: tuple[Graha, ...]

@dataclass(frozen=True)
class D1Chart:
    """Complete D1 (Rashi) chart for a profile.

    Contains three views of the same data:
    - planets: each graha's full placement
    - houses: 12 houses, each with its sign and planets
    - signs: 12 signs, each with its planets

    All three are derived from the same graha placements, so they
    cannot disagree. Use `planets` for graha-centric queries, `houses`
    for North Indian rendering, `signs` for South Indian rendering.
    """
    ascendant: AscendantInfo
    planets: dict[Graha, PlanetInChart]
    houses: dict[int, HouseInfo]
    signs: dict[int, SignInfo]
    conjunctions: tuple[Conjunction, ...] = ()
    aspects: tuple[Aspect, ...] = ()

    def planets_in_house(self, house_number: int) -> tuple[Graha, ...]:
        """Return the grahas in a given house."""
        return self.houses[house_number].planets

    def planets_in_sign(self, sign_index: int) -> tuple[Graha, ...]:
        """Return the grahas in a given sign."""
        return self.signs[sign_index].planets




