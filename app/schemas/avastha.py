"""Pydantic response models for Avastha."""

from pydantic import BaseModel, ConfigDict


class BaladiAvasthaResponse(BaseModel):
    """Baladi Avastha for a single planet."""
    model_config = ConfigDict(extra="forbid")

    avastha: str
    degree_in_sign: float
    is_odd_sign: bool


class DeepthadiAvasthaResponse(BaseModel):
    """Deepthadi Avastha for a single planet."""
    model_config = ConfigDict(extra="forbid")

    avastha: str
    dignity_primary: str


class AvasthaPlanetResponse(BaseModel):
    """Complete Avastha for a single planet."""
    model_config = ConfigDict(extra="forbid")

    baladi: BaladiAvasthaResponse
    deepthadi: DeepthadiAvasthaResponse


class AvasthaResponse(BaseModel):
    """Complete Avastha for all seven planets."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    planets: dict[str, AvasthaPlanetResponse]