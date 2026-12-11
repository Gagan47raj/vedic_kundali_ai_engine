"""Pydantic response models for the Dasha API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DashaPeriodResponse(BaseModel):
    """A single Dasha period in the API response."""
    model_config = ConfigDict(extra="forbid")

    lord: str
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool
    
class ActiveDashaResponse(BaseModel):
    """The active Mahadasha, Antardasha, and Pratyantardasha at a moment."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    query_datetime: datetime
    mahadasha: DashaPeriodResponse
    antardasha: DashaPeriodResponse
    pratyantardasha: DashaPeriodResponse

class AntardashaResponse(BaseModel):
    """An Antardasha with its Pratyantardashas."""
    model_config = ConfigDict(extra="forbid")

    lord: str
    mahadasha_lord: str
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool
    pratyantardashas: list[DashaPeriodResponse]


class MahadashaResponse(BaseModel):
    """A Mahadasha with its Antardashas."""
    model_config = ConfigDict(extra="forbid")

    lord: str
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool
    antardashas: list[AntardashaResponse]


class DashaTreeResponse(BaseModel):
    """Complete Dasha tree for a profile."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    moon_longitude: float
    birth_datetime: datetime
    mahadashas: list[MahadashaResponse]

class TimelinePeriodResponse(BaseModel):
    """A single period in the flat timeline."""
    model_config = ConfigDict(extra="forbid")

    level: str
    lord: str
    parent_lord: str | None
    grandparent_lord: str | None
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool


class TimelineResponse(BaseModel):
    """A paginated flat Dasha timeline."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    level_filter: str | None
    total: int
    skip: int
    limit: int
    periods: list[TimelinePeriodResponse]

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