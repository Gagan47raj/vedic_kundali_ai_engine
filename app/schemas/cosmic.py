"""Pydantic response models for the Cosmic Explorer API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class HeliocentricPlanetResponse(BaseModel):
    """A single planet's heliocentric position."""
    model_config = ConfigDict(extra="forbid")

    name: str
    x: float
    y: float
    z: float
    distance_au: float
    orbital_period_days: float
    orbital_speed_km_s: float


class HeliocentricPositionsResponse(BaseModel):
    """Heliocentric positions for all planets at a datetime."""
    model_config = ConfigDict(extra="forbid")

    date: str
    planets: list[HeliocentricPlanetResponse]


class GeocentricPlanetResponse(BaseModel):
    """A single planet's geocentric sidereal position."""
    model_config = ConfigDict(extra="forbid")

    longitude: float
    latitude: float
    speed: float
    retrograde: bool
    sign_index: int
    sign_name: str
    degree_in_sign: float
    nakshatra: str
    pada: int


class AscendantResponse(BaseModel):
    """Ascendant information."""
    model_config = ConfigDict(extra="forbid")

    longitude: float
    sign_index: int
    sign_name: str
    degree_in_sign: float


class LunarNodeResponse(BaseModel):
    """Lunar node (Rahu/Ketu) position."""
    model_config = ConfigDict(extra="forbid")

    longitude: float


class GeocentricPositionsResponse(BaseModel):
    """Geocentric sidereal positions for all planets at a datetime."""
    model_config = ConfigDict(extra="forbid")

    date: str
    ayanamsa: str
    ayanamsa_value: float
    planets: dict[str, GeocentricPlanetResponse]
    ascendant: Optional[AscendantResponse] = None
    rahu: Optional[LunarNodeResponse] = None
    ketu: Optional[LunarNodeResponse] = None


class OrbitalElementResponse(BaseModel):
    """Orbital elements for a single planet."""
    model_config = ConfigDict(extra="forbid")

    name: str
    semi_major_axis_au: float
    eccentricity: float
    inclination_deg: float
    longitude_of_ascending_node_deg: float
    argument_of_perihelion_deg: float
    mean_anomaly_deg: float
    orbital_period_days: float


class OrbitalElementsResponse(BaseModel):
    """Orbital elements for all planets."""
    model_config = ConfigDict(extra="forbid")

    planets: list[OrbitalElementResponse]


class EphemerisStepResponse(BaseModel):
    """Single step in an ephemeris range."""
    model_config = ConfigDict(extra="forbid")

    date: str
    planets: dict[str, dict]


class EphemerisRangeResponse(BaseModel):
    """Ephemeris data for a date range."""
    model_config = ConfigDict(extra="forbid")

    from_date: str
    to_date: str
    step_hours: int
    steps: list[EphemerisStepResponse]