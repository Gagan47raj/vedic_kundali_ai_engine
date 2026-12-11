"""Pydantic response models for Shadbala."""

from pydantic import BaseModel, ConfigDict


class ShadbalaPlanetResponse(BaseModel):
    """Shadbala for a single planet."""
    model_config = ConfigDict(extra="forbid")

    sthana_bala: float
    dig_bala: float
    kala_bala: float
    cheshta_bala: float
    naisargika_bala: float
    drik_bala: float
    total_rupas: float


class ShadbalaResponse(BaseModel):
    """Shadbala for all seven planets."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    method_version: str = "simplified_1.0"
    planets: dict[str, ShadbalaPlanetResponse]