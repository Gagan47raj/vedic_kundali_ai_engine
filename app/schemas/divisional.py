"""Pydantic response schemas for divisional charts."""

from pydantic import BaseModel, ConfigDict


class DivisionalPlacementResponse(BaseModel):
    """A graha's placement in a divisional chart."""
    model_config = ConfigDict(extra="forbid")

    graha: str
    source_longitude: float
    source_sign_index: int
    source_degree: float
    divisional_sign_index: int
    divisional_sign_name: str


class DivisionalChartResponse(BaseModel):
    """Complete divisional chart response."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    chart_type: str
    division: int
    ascendant_sign_index: int
    ascendant_sign_name: str
    placements: dict[str, DivisionalPlacementResponse]
    sign_planets: dict[int, list[str]]