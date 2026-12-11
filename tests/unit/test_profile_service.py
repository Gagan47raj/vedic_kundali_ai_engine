"""Unit tests for ProfileService UTC conversion (Phase 2.9 logic, tested here)."""

from datetime import date, time, timezone

from app.services.profile_service import ProfileService
import pytest
from app.core.exceptions import AmbiguousTimeError, NonExistentTimeError


from unittest.mock import AsyncMock
from datetime import date, time
from app.schemas.profile import ProfileResponse

def test_utc_conversion_matches_test_profile() -> None:
    """The project's reference profile: 1999-11-16 23:30 Asia/Kolkata -> 18:00 UTC."""
    result = ProfileService._compute_utc_birth_datetime(
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30),
        timezone_str="Asia/Kolkata",
    )
    assert result == __import__("datetime").datetime(
        1999, 11, 16, 18, 0, tzinfo=timezone.utc
    )
    assert result.tzinfo is not None


def test_utc_conversion_utc_timezone() -> None:
    result = ProfileService._compute_utc_birth_datetime(
        date_of_birth=date(2000, 1, 1),
        time_of_birth=time(12, 0),
        timezone_str="UTC",
    )
    assert result.hour == 12
    assert result.tzinfo == timezone.utc


def test_utc_conversion_dst_aware() -> None:
    """US Eastern on 2020-07-01 is EDT (UTC-4), not EST (UTC-5)."""
    result = ProfileService._compute_utc_birth_datetime(
        date_of_birth=date(2020, 7, 1),
        time_of_birth=time(12, 0),
        timezone_str="America/New_York",
    )
    assert result.hour == 16  # 12:00 EDT = 16:00 UTC

def _sample_profile(profile_id: str = "prof_1", is_primary: bool = False) -> ProfileResponse:
    from datetime import datetime, timezone
    return ProfileResponse(
        id=profile_id,
        user_id="usr_test",
        name="Test",
        date_of_birth=date(1990, 1, 1),
        time_of_birth=time(12, 0),
        place_of_birth="Test",
        latitude=0.0,
        longitude=0.0,
        timezone="UTC",
        utc_birth_datetime=datetime(1990, 1, 1, 12, 0, tzinfo=timezone.utc),
        is_primary=is_primary,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.mark.asyncio
async def test_delete_primary_promotes_newest_remaining_service() -> None:
    """Service-level: deleting a primary profile calls set_primary on the newest other."""
    repo = AsyncMock()
    repo.find_by_id.return_value = _sample_profile(is_primary=True)
    repo.delete_profile.return_value = True
    repo.find_newest_other.return_value = _sample_profile("prof_2")

    from app.services.profile_service import ProfileService

    service = ProfileService(repo)
    result = await service.delete_profile(profile_id="prof_1", user_id="usr_test")

    assert result is True
    repo.find_newest_other.assert_awaited_once_with(
        user_id="usr_test", exclude_profile_id="prof_1"
    )
    repo.set_primary.assert_awaited_once_with(
        profile_id="prof_2", user_id="usr_test"
    )


@pytest.mark.asyncio
async def test_delete_non_primary_does_not_promote() -> None:
    repo = AsyncMock()
    repo.find_by_id.return_value = _sample_profile(is_primary=False)
    repo.delete_profile.return_value = True

    from app.services.profile_service import ProfileService

    service = ProfileService(repo)
    result = await service.delete_profile(profile_id="prof_1", user_id="usr_test")

    assert result is True
    repo.find_newest_other.assert_not_awaited()
    repo.set_primary.assert_not_awaited()


@pytest.mark.asyncio
async def test_delete_wrong_user_returns_false() -> None:
    repo = AsyncMock()
    repo.find_by_id.return_value = None

    from app.services.profile_service import ProfileService

    service = ProfileService(repo)
    result = await service.delete_profile(profile_id="prof_1", user_id="usr_other")

    assert result is False
    repo.delete_profile.assert_not_awaited()

def test_ambiguous_time_raises() -> None:
    """2024-11-03 01:30 America/New_York occurs twice (EDT then EST)."""
    with pytest.raises(AmbiguousTimeError) as exc_info:
        ProfileService._compute_utc_birth_datetime(
            date_of_birth=date(2024, 11, 3),
            time_of_birth=time(1, 30),
            timezone_str="America/New_York",
        )
    assert "occurs twice" in str(exc_info.value)


def test_nonexistent_time_raises() -> None:
    """2024-03-10 02:30 America/New_York does not exist (clocks jump 02:00->03:00)."""
    with pytest.raises(NonExistentTimeError) as exc_info:
        ProfileService._compute_utc_birth_datetime(
            date_of_birth=date(2024, 3, 10),
            time_of_birth=time(2, 30),
            timezone_str="America/New_York",
        )
    assert "does not exist" in str(exc_info.value)


def test_valid_time_near_dst_transition_does_not_raise() -> None:
    """03:30 on 2024-03-10 is after the spring-forward gap and is valid."""
    result = ProfileService._compute_utc_birth_datetime(
        date_of_birth=date(2024, 3, 10),
        time_of_birth=time(3, 30),
        timezone_str="America/New_York",
    )
    # 03:30 EDT = 07:30 UTC
    assert result.hour == 7
    assert result.minute == 30


def test_ist_never_ambiguous_or_nonexistent() -> None:
    """Asia/Kolkata has no DST; reference profile must still work."""
    result = ProfileService._compute_utc_birth_datetime(
        date_of_birth=date(1999, 11, 16),
        time_of_birth=time(23, 30),
        timezone_str="Asia/Kolkata",
    )
    assert result.hour == 18
    assert result.minute == 0