"""Pydantic response models for the D1 chart API.

These schemas define the JSON contract between backend and frontend.
The frontend renders this structure; it never recalculates positions.
"""

from pydantic import BaseModel, ConfigDict


class ConventionsUsed(BaseModel):
    """Conventions that produced this chart. Self-describing results."""
    model_config = ConfigDict(extra="forbid")

    ayanamsa: str
    node_type: str
    house_system: str
    zodiac: str


class DignityInfo(BaseModel):
    """Dignity classification for a planet."""
    model_config = ConfigDict(extra="forbid")

    states: list[str]
    primary: str
    is_exalted: bool
    is_debilitated: bool
    is_own_sign: bool
    is_mool_trikona: bool
    exaltation_strength: float


class CombustionInfo(BaseModel):
    """Combustion classification for a planet."""
    model_config = ConfigDict(extra="forbid")

    is_combust: bool
    separation: float
    orb: float
    reason: str


class PlanetInfo(BaseModel):
    """Complete placement of one graha in the D1 chart."""
    model_config = ConfigDict(extra="forbid")

    graha: str
    longitude: float
    sign_index: int
    sign_name: str
    degree_in_sign: float
    house_number: int
    nakshatra_name: str
    pada: int
    is_retrograde: bool
    dignity: DignityInfo
    combustion: CombustionInfo


class HouseInfoResponse(BaseModel):
    """One house in the D1 chart."""
    model_config = ConfigDict(extra="forbid")

    house_number: int
    sign_index: int
    sign_name: str
    house_lord: str
    planets: list[str]


class SignInfoResponse(BaseModel):
    """One sign in the D1 chart."""
    model_config = ConfigDict(extra="forbid")

    sign_index: int
    sign_name: str
    planets: list[str]


class ConjunctionInfo(BaseModel):
    """A conjunction of two or more planets in one sign."""
    model_config = ConfigDict(extra="forbid")

    sign_index: int
    sign_name: str
    house_number: int
    planets: list[str]
    is_stellium: bool


class AspectInfo(BaseModel):
    """A Vedic aspect from one planet to a house."""
    model_config = ConfigDict(extra="forbid")

    aspecting_planet: str
    aspect_type: str
    aspected_house: int
    aspected_sign_index: int
    aspected_sign_name: str
    aspected_planets: list[str]


class AscendantInfoResponse(BaseModel):
    """Ascendant placement."""
    model_config = ConfigDict(extra="forbid")

    longitude: float
    sign_index: int
    sign_name: str
    degree_in_sign: float


class D1ChartResponse(BaseModel):
    """Complete D1 chart response.

    This is the top-level object returned by GET /api/v1/charts/{profile_id}/d1.
    """
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    ascendant: AscendantInfoResponse
    conventions_used: ConventionsUsed
    planets: dict[str, PlanetInfo]
    houses: dict[int, HouseInfoResponse]
    signs: dict[int, SignInfoResponse]
    conjunctions: list[ConjunctionInfo]
    aspects: list[AspectInfo]