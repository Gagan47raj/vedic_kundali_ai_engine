"""Pydantic schemas for Kundali profile request and response contracts."""

from datetime import date, datetime, time
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


# ---------------------------------------------------------------------------
# Constants and constrained types
# ---------------------------------------------------------------------------

# IANA timezone identifiers are limited to the tz database shipped with Python.
# This is not an exhaustive list; it validates that the string is a known zone.
def _validate_iana_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(
            f"Unknown IANA timezone: {value!r}. "
            "Use a valid identifier such as 'Asia/Kolkata'."
        ) from exc
    return value


IanaTimezone = Annotated[str, Field(min_length=1, max_length=64)]
Latitude = Annotated[float, Field(ge=-90.0, le=90.0)]
Longitude = Annotated[float, Field(ge=-180.0, le=180.0)]


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------


class BirthInput(BaseModel):
    """Raw birth details as supplied by the client.

    Timezone is an IANA identifier. The client must NOT send a UTC offset
    computed from the browser; the backend derives UTC from this input.
    """

    model_config = ConfigDict(extra="forbid")

    date_of_birth: date
    time_of_birth: time
    place_of_birth: str = Field(min_length=1, max_length=200)
    latitude: Latitude
    longitude: Longitude
    timezone: IanaTimezone

    @field_validator("timezone")
    @classmethod
    def _timezone_must_be_iana(cls, value: str) -> str:
        return _validate_iana_timezone(value)


class ProfileCreateRequest(BirthInput):
    """Request body for creating a Kundali profile."""

    name: str = Field(min_length=1, max_length=100)


class ProfileUpdateRequest(BaseModel):
    """Request body for updating an existing profile.

    All fields are optional. Only provided fields are updated.
    The `timezone` field, if provided, must be a valid IANA identifier.
    """

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=100)
    date_of_birth: date | None = None
    time_of_birth: time | None = None
    place_of_birth: str | None = Field(default=None, min_length=1, max_length=200)
    latitude: Latitude | None = None
    longitude: Longitude | None = None
    timezone: IanaTimezone | None = None

    @field_validator("timezone")
    @classmethod
    def _timezone_must_be_iana(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_iana_timezone(value)

    @model_validator(mode="after")
    def _at_least_one_field(self) -> "ProfileUpdateRequest":
        """Reject empty PATCH payloads. A client sending {} is almost certainly a bug."""
        if not any(
            v is not None
            for v in [
                self.name,
                self.date_of_birth,
                self.time_of_birth,
                self.place_of_birth,
                self.latitude,
                self.longitude,
                self.timezone,
            ]
        ):
            raise ValueError(
                "At least one field must be provided for a partial update."
            )
        return self


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------


class ProfileResponse(BaseModel):
    """Kundali profile as returned by the API.

    Includes both the original birth input and the computed UTC birth datetime.
    The `id` field is the profile identifier; it is never the MongoDB `_id`.
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    user_id: str
    name: str
    date_of_birth: date
    time_of_birth: time
    place_of_birth: str
    latitude: float
    longitude: float
    timezone: str
    utc_birth_datetime: AwareDatetime
    is_primary: bool = False
    created_at: AwareDatetime
    updated_at: AwareDatetime


class ProfileListResponse(BaseModel):
    """Paginated list of profiles for the authenticated user."""

    model_config = ConfigDict(extra="forbid")

    total: int
    items: list[ProfileResponse]