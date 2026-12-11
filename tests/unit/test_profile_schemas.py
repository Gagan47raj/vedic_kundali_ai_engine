"""Unit tests for profile Pydantic schemas."""

from datetime import date, time, timezone

import pytest
from pydantic import ValidationError

from app.schemas.profile import (
    BirthInput,
    ProfileCreateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)


# ---------------------------------------------------------------------------
# BirthInput validation
# ---------------------------------------------------------------------------


def test_birth_input_valid() -> None:
    obj = BirthInput(
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30),
        place_of_birth="Delhi, India",
        latitude=28.62137,
        longitude=77.2148,
        timezone="Asia/Kolkata",
    )
    assert obj.timezone == "Asia/Kolkata"
    assert obj.latitude == 28.62137


def test_birth_input_rejects_unknown_timezone() -> None:
    with pytest.raises(ValidationError) as exc_info:
        BirthInput(
            date_of_birth=date(1999, 11, 16),
            time_of_birth=time(23, 30),
            place_of_birth="Delhi, India",
            latitude=28.62137,
            longitude=77.2148,
            timezone="Asia/NotATimezone",
        )
    assert "Unknown IANA timezone" in str(exc_info.value)


def test_birth_input_rejects_out_of_range_latitude() -> None:
    with pytest.raises(ValidationError):
        BirthInput(
            date_of_birth=date(1999, 11, 16),
            time_of_birth=time(23, 30),
            place_of_birth="Delhi, India",
            latitude=91.0,
            longitude=77.2148,
            timezone="Asia/Kolkata",
        )



def test_birth_input_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError) as exc_info:
        BirthInput(
            date_of_birth=date(1999, 11, 16),
            time_of_birth=time(23, 30),
            place_of_birth="Delhi, India",
            latitude=28.62137,
            longitude=77.2148,
            timezone="Asia/Kolkata",
            unexpected_field="should fail",
        )
    assert "unexpected_field" in str(exc_info.value)


# ---------------------------------------------------------------------------
# ProfileCreateRequest
# ---------------------------------------------------------------------------


def test_profile_create_requires_name() -> None:
    with pytest.raises(ValidationError):
        ProfileCreateRequest(
            date_of_birth=date(1999, 11, 16),
            time_of_birth=time(23, 30),
            place_of_birth="Delhi, India",
            latitude=28.62137,
            longitude=77.2148,
            timezone="Asia/Kolkata",
        )


def test_profile_create_valid() -> None:
    obj = ProfileCreateRequest(
        name="Gagan",
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30),
        place_of_birth="Delhi, India",
        latitude=28.62137,
        longitude=77.2148,
        timezone="Asia/Kolkata",
    )
    assert obj.name == "Gagan"


# ---------------------------------------------------------------------------
# ProfileUpdateRequest
# ---------------------------------------------------------------------------


def test_profile_update_rejects_empty_payload() -> None:
    with pytest.raises(
        ValidationError,
        match="At least one field must be provided",
    ):
        ProfileUpdateRequest()


def test_profile_update_partial() -> None:
    obj = ProfileUpdateRequest(name="New Name")

    assert obj.name == "New Name"
    assert obj.timezone is None


def test_profile_update_rejects_bad_timezone() -> None:
    with pytest.raises(ValidationError):
        ProfileUpdateRequest(timezone="Not/AZone")


# ---------------------------------------------------------------------------
# ProfileResponse
# ---------------------------------------------------------------------------


def test_profile_response_requires_aware_datetimes() -> None:
    with pytest.raises(ValidationError):
        ProfileResponse(
            id="abc",
            user_id="user1",
            name="Gagan",
            date_of_birth=date(1999, 11, 16),
            time_of_birth=time(23, 30),
            place_of_birth="Delhi",
            latitude=28.6,
            longitude=77.2,
            timezone="Asia/Kolkata",
            utc_birth_datetime=__import__("datetime").datetime(1999, 11, 16, 18, 0),  # naive
            created_at=__import__("datetime").datetime.now(timezone.utc),
            updated_at=__import__("datetime").datetime.now(timezone.utc),
        )


def test_profile_response_valid() -> None:
    from datetime import datetime

    obj = ProfileResponse(
        id="prof_1",
        user_id="user_1",
        name="Gagan",
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30),
        place_of_birth="Delhi, India",
        latitude=28.62137,
        longitude=77.2148,
        timezone="Asia/Kolkata",
        utc_birth_datetime=datetime(1999, 11, 16, 18, 0, tzinfo=timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    assert obj.id == "prof_1"
    assert obj.is_primary is False