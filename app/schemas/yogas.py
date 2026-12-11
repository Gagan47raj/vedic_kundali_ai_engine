"""Pydantic response models for Yogas."""

from pydantic import BaseModel, ConfigDict


class YogaResponse(BaseModel):
    """A single detected Yoga."""
    model_config = ConfigDict(extra="forbid")

    name: str
    category: str
    planets: list[str]
    description: str
    strength: str


class YogasResponse(BaseModel):
    """All detected Yogas for a profile."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    total: int
    yogas: list[YogaResponse]