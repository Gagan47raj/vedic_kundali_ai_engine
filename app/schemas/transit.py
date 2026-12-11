"""Pydantic response models for the transit API."""

from pydantic import BaseModel, ConfigDict


class TransitPositionResponse(BaseModel):
    """A single graha's transit position."""
    model_config = ConfigDict(extra="forbid")

    graha: str
    longitude: float
    sign_index: int
    sign_name: str
    degree_in_sign: float
    is_retrograde: bool


class TransitPositionsResponse(BaseModel):
    """Transit positions for all nine grahas at a datetime."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    target_datetime: str
    ayanamsa: str
    node_type: str
    positions: dict[str, TransitPositionResponse]

class TransitSignResponse(BaseModel):
    """Sign comparison for a single graha."""
    model_config = ConfigDict(extra="forbid")

    graha: str
    natal_sign_index: int
    natal_sign_name: str
    transit_sign_index: int
    transit_sign_name: str
    transit_sign_lord: str
    is_same_sign: bool
    is_opposite_sign: bool


class TransitSignsResponse(BaseModel):
    """Sign comparison for all nine grahas at a datetime."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    target_datetime: str
    reports: list[TransitSignResponse]

class TransitHouseResponse(BaseModel):
    """House comparison for a single graha."""
    model_config = ConfigDict(extra="forbid")

    graha: str
    natal_house: int
    natal_sign_index: int
    transit_house: int
    transit_sign_index: int
    transit_sign_name: str
    transit_sign_lord: str
    house_lord: str


class TransitHousesResponse(BaseModel):
    """House comparison for all nine grahas at a datetime."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    target_datetime: str
    natal_ascendant_sign_index: int
    reports: list[TransitHouseResponse]

class TransitConjunctionResponse(BaseModel):
    """A single transit conjunction over a natal planet."""
    model_config = ConfigDict(extra="forbid")

    transit_graha: str
    natal_graha: str
    sign_index: int
    sign_name: str
    house_number: int
    transit_sign_lord: str


class TransitConjunctionsResponse(BaseModel):
    """All transit conjunctions at a datetime."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    target_datetime: str
    conjunctions: list[TransitConjunctionResponse]

class RetrogradeStatusResponse(BaseModel):
    """Retrograde status for all grahas at a datetime."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    target_datetime: str
    retrogrades: dict[str, bool]


class StationResponse(BaseModel):
    """A single station event."""
    model_config = ConfigDict(extra="forbid")

    graha: str
    station_date: str
    station_type: str
    sign_index: int
    sign_name: str


class StationsResponse(BaseModel):
    """All stations in a date range."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    from_date: str
    to_date: str
    stations: list[StationResponse]

class IngressResponse(BaseModel):
    """A single ingress event."""
    model_config = ConfigDict(extra="forbid")

    graha: str
    ingress_date: str
    from_sign_index: int
    from_sign_name: str
    to_sign_index: int
    to_sign_name: str
    direction: str


class IngressesResponse(BaseModel):
    """All ingresses in a date range."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    from_date: str
    to_date: str
    ingresses: list[IngressResponse]

class CacheStatsResponse(BaseModel):
    """Transit cache statistics."""
    model_config = ConfigDict(extra="forbid")

    hits: int
    misses: int
    positions_size: int
    retrogrades_size: int
    max_size: int


class HistoricalTransitDayResponse(BaseModel):
    """One day in a historical/future transit summary."""
    model_config = ConfigDict(extra="forbid")

    date: str
    signs: dict[str, int]
    houses: dict[str, int]
    retrogrades: dict[str, bool]


class HistoricalTransitResponse(BaseModel):
    """Historical/future transit summary for a date range."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    from_date: str
    to_date: str
    natal_ascendant_sign_index: int
    days: list[HistoricalTransitDayResponse]

class TimelineEventResponse(BaseModel):
    """A single event in the transit timeline."""
    model_config = ConfigDict(extra="forbid")

    event_type: str
    event_date: str
    graha: str
    description: str
    sign_index: int
    sign_name: str
    house_number: int
    natal_graha: str | None
    direction: str | None


class TransitTimelineResponse(BaseModel):
    """A paginated transit timeline."""
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "1.0"
    profile_id: str
    from_date: str
    to_date: str
    total: int
    skip: int
    limit: int
    events: list[TimelineEventResponse]