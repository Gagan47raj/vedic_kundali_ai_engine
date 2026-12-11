"""Pydantic response models for Vimsopaka Bala."""

from pydantic import BaseModel, ConfigDict


class VimsopakaPlanetResponse(BaseModel):
    """Vimsopaka Bala for a single planet."""
    model_config = ConfigDict(extra="forbid")

    d1_score: float
    d2_score: float
    d3_score: float
    d9_score: float
    d12_score: float
    d30_score: float
    total_score: float


class VimsopakaBalaResponse(BaseModel):
    """Vimsopaka Bala for all seven planets."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    method_version: str = "shadvarga_1.0"
    planets: dict[str, VimsopakaPlanetResponse]