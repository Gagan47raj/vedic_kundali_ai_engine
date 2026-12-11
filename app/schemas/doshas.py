"""Pydantic response models for Doshas."""

from pydantic import BaseModel, ConfigDict


class DoshaResponse(BaseModel):
    """A single detected Dosha."""
    model_config = ConfigDict(extra="forbid")

    name: str
    severity: str
    planets: list[str]
    houses: list[int]
    description: str


class DoshasResponse(BaseModel):
    """All detected Doshas for a profile."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    total: int
    doshas: list[DoshaResponse]