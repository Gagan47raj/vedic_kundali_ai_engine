"""Pydantic response models for Panchanga."""

from pydantic import BaseModel, ConfigDict


class TithiResponse(BaseModel):
    """Tithi details."""
    model_config = ConfigDict(extra="forbid")

    tithi_number: int
    tithi_name: str
    paksha: str
    fraction_elapsed: float


class NakshatraResponse(BaseModel):
    """Nakshatra details."""
    model_config = ConfigDict(extra="forbid")

    nakshatra_index: int
    nakshatra_name: str
    pada: int
    lord: str


class YogaResponse(BaseModel):
    """Yoga details."""
    model_config = ConfigDict(extra="forbid")

    yoga_number: int
    yoga_name: str
    fraction_elapsed: float


class KaranaResponse(BaseModel):
    """Karana details."""
    model_config = ConfigDict(extra="forbid")

    karana_number: int
    karana_name: str
    is_movable: bool


class VaraResponse(BaseModel):
    """Vara details."""
    model_config = ConfigDict(extra="forbid")

    vara_number: int
    vara_name: str
    ruling_planet: str


class PanchangaResponse(BaseModel):
    """Complete Panchanga for a profile."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    datetime: str
    tithi: TithiResponse
    nakshatra: NakshatraResponse
    yoga: YogaResponse
    karana: KaranaResponse
    vara: VaraResponse