"""Pydantic response models for Bhavabala."""

from pydantic import BaseModel, ConfigDict


class BhavabalaHouseResponse(BaseModel):
    """Bhavabala for a single house."""
    model_config = ConfigDict(extra="forbid")

    house_number: int
    sign_index: int
    sign_name: str
    house_lord: str
    bhavadhipati_bala: float
    bhava_yuti_bala: float
    bhava_drishti_bala: float
    total_rupas: float


class BhavabalaResponse(BaseModel):
    """Bhavabala for all 12 houses."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    method_version: str = "simplified_1.0"
    houses: dict[int, BhavabalaHouseResponse]