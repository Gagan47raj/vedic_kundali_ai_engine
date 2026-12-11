"""Pydantic models for compatibility API."""

from pydantic import BaseModel, ConfigDict


class BirthDataRequest(BaseModel):
    """Birth data for anonymous compatibility."""
    model_config = ConfigDict(extra="forbid")

    name: str
    date_of_birth: str  # ISO date
    time_of_birth: str  # ISO time
    place_of_birth: str
    latitude: float
    longitude: float
    timezone: str


class AshtakootaRequest(BaseModel):
    """Request for Ashtakoota compatibility."""
    model_config = ConfigDict(extra="forbid")

    bride_profile_id: str | None = None
    groom_profile_id: str | None = None
    bride_birth_data: BirthDataRequest | None = None
    groom_birth_data: BirthDataRequest | None = None


class AshtakootaResponse(BaseModel):
    """Ashtakoota result."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    bride_name: str
    groom_name: str
    varna: int
    vashya: int
    tara: int
    yoni: int
    graha_maitri: int
    gana: int
    bhakoot: int
    nadi: int
    total: int
    max_total: int = 36

class ManglikStatusResponse(BaseModel):
    """Manglik status for one profile."""
    model_config = ConfigDict(extra="forbid")

    is_manglik: bool
    severity: str
    house: int | None
    description: str


class ManglikPairResponse(BaseModel):
    """Manglik compatibility for a pair."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    bride_name: str
    groom_name: str
    bride_status: ManglikStatusResponse
    groom_status: ManglikStatusResponse
    compatibility: str
    recommendation: str

class CompatibilityReportResponse(BaseModel):
    """Full compatibility report for a pair."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    bride_name: str
    groom_name: str
    ashtakoota: AshtakootaResponse
    manglik: ManglikPairResponse
    overall_verdict: str
    recommendation: str