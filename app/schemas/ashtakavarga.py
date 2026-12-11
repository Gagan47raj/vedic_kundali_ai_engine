"""Pydantic response models for Ashtakavarga APIs."""

from pydantic import BaseModel, ConfigDict


class SarvashtakavargaResponse(BaseModel):
    """Sarvashtakavarga for a profile."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    bindus: list[int]
    total: int
    sign_totals: dict[str, int]

class ShodhanaResponse(BaseModel):
    """Shodhana result for all seven planets."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    planets: dict[str, dict]


class ShodhanaPlanetResponse(BaseModel):
    """Shodhana result for a single planet."""
    model_config = ConfigDict(extra="forbid")

    original_bindus: list[int]
    trikona_bindus: list[int]
    ekadhipatya_bindus: list[int]

class ShodhyaPindaPlanetResponse(BaseModel):
    """Shodhya Pinda for a single planet."""
    model_config = ConfigDict(extra="forbid")

    shodhya_pinda: int
    reduced_bindus: list[int]
    rasi_gunakara_products: list[int]


class ShodhyaPindaResponse(BaseModel):
    """Shodhya Pinda for all seven planets."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    planets: dict[str, ShodhyaPindaPlanetResponse]