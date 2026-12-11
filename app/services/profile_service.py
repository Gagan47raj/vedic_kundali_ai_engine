"""Profile service: orchestrates validation, UTC conversion, and persistence."""

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.exceptions import AmbiguousTimeError, NonExistentTimeError
from app.repositories.profile_repo import ProfileRepository
from app.schemas.profile import (
    ProfileCreateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)

from app.core.exceptions import (
    AmbiguousTimeError,
    NonExistentTimeError,
)



class ProfileService:
    """Business logic for Kundali profile management."""

    def __init__(self, repo: ProfileRepository) -> None:
        self._repo = repo

    @staticmethod
    def _compute_utc_birth_datetime(
        date_of_birth: date,
        time_of_birth: time,
        timezone_str: str,
    ) -> datetime:
        """Convert local birth date+time+timezone to aware UTC datetime.

        Raises:
            AmbiguousTimeError: Local time occurs twice during DST fall-back.
            NonExistentTimeError: Local time does not exist during DST spring-forward.
        """
        tz = ZoneInfo(timezone_str)
        naive_local = datetime.combine(date_of_birth, time_of_birth)

        # Generate both possible interpretations of the local time.
        valid_utc_candidates = []

        for fold in (0, 1):
            local_dt = naive_local.replace(tzinfo=tz, fold=fold)
            utc_dt = local_dt.astimezone(timezone.utc)

            # Convert back to the original timezone.
            round_trip = utc_dt.astimezone(tz)

            # A valid local time must survive the round trip.
            if round_trip.replace(tzinfo=None) == naive_local:
                valid_utc_candidates.append(utc_dt)

        # No valid interpretation means the local time never existed.
        if not valid_utc_candidates:
            raise NonExistentTimeError(
                f"The local time {naive_local.isoformat()} on "
                f"{date_of_birth.isoformat()} in {timezone_str} does not exist "
                f"due to a daylight saving time transition."
            )

        # Two different valid UTC instants mean the local time is ambiguous.
        unique_candidates = set(valid_utc_candidates)

        if len(unique_candidates) > 1:
            raise AmbiguousTimeError(
                f"The local time {naive_local.isoformat()} on "
                f"{date_of_birth.isoformat()} in {timezone_str} occurs twice "
                f"due to a daylight saving time transition. "
                f"Please verify the birth time (before or after the clock change)."
            )

        return valid_utc_candidates[0]


    async def create_profile(
        self, *, user_id: str, request: ProfileCreateRequest
    ) -> ProfileResponse:
        
        utc_birth_datetime = self._compute_utc_birth_datetime(
            date_of_birth=request.date_of_birth,
            time_of_birth=request.time_of_birth,
            timezone_str=request.timezone,
        )

        return await self._repo.create_profile(
            user_id=user_id,
            name=request.name,
            date_of_birth=request.date_of_birth,
            time_of_birth=request.time_of_birth,
            place_of_birth=request.place_of_birth,
            latitude=request.latitude,
            longitude=request.longitude,
            timezone=request.timezone,
            utc_birth_datetime=utc_birth_datetime,
        )

    async def get_profile(
        self, *, profile_id: str, user_id: str
    ) -> ProfileResponse | None:
        """Return the profile if it belongs to user_id, else None."""
        return await self._repo.find_by_id(profile_id=profile_id, user_id=user_id)

    async def list_profiles(
        self, *, user_id: str, skip: int = 0, limit: int = 50
    ) -> tuple[int, list[ProfileResponse]]:
        """Return (total, page) of profiles for user_id."""
        return await self._repo.list_by_user(user_id=user_id, skip=skip, limit=limit)

    async def update_profile(
        self,
        *,
        profile_id: str,
        user_id: str,
        request: ProfileUpdateRequest,
    ) -> ProfileResponse | None:
        """Apply a partial update to a profile owned by user_id.

        If any birth-related field changes (date_of_birth, time_of_birth,
        timezone), utc_birth_datetime is recomputed from the merged values.
        Returns None if the profile does not exist or belongs to another user.
        """
        # Load the existing profile to merge with the update payload.
        existing = await self._repo.find_by_id(
            profile_id=profile_id, user_id=user_id
        )
        if existing is None:
            return None

        # Build the updates dict from only the fields the client provided.
        updates: dict = {}
        if request.name is not None:
            updates["name"] = request.name
        if request.place_of_birth is not None:
            updates["place_of_birth"] = request.place_of_birth
        if request.latitude is not None:
            updates["latitude"] = request.latitude
        if request.longitude is not None:
            updates["longitude"] = request.longitude

        # Determine whether utc_birth_datetime needs recomputation.
        birth_field_changed = (
            request.date_of_birth is not None
            or request.time_of_birth is not None
            or request.timezone is not None
        )

        if birth_field_changed:
            merged_dob = (
                request.date_of_birth
                if request.date_of_birth is not None
                else existing.date_of_birth
            )
            merged_tob = (
                request.time_of_birth
                if request.time_of_birth is not None
                else existing.time_of_birth
            )
            merged_tz = (
                request.timezone
                if request.timezone is not None
                else existing.timezone
            )
            updates["date_of_birth"] = merged_dob
            # Repository stores time_of_birth as ISO string
            updates["time_of_birth"] = merged_tob.isoformat()
            updates["timezone"] = merged_tz
            updates["utc_birth_datetime"] = self._compute_utc_birth_datetime(
                date_of_birth=merged_dob,
                time_of_birth=merged_tob,
                timezone_str=merged_tz,
            )

        return await self._repo.update_profile(
            profile_id=profile_id, user_id=user_id, updates=updates
        )

    async def delete_profile(
        self, *, profile_id: str, user_id: str
    ) -> bool:
        """Delete a profile and promote a replacement primary if needed.

        Returns True if deleted, False if the profile does not exist or
        belongs to another user.
        """
        # Read the profile first to determine if it is primary.
        existing = await self._repo.find_by_id(
            profile_id=profile_id, user_id=user_id
        )
        if existing is None:
            return False

        was_primary = existing.is_primary
        deleted = await self._repo.delete_profile(
            profile_id=profile_id, user_id=user_id
        )
        if not deleted:
            return False

        # If the deleted profile was primary, promote the newest remaining.
        if was_primary:
            replacement = await self._repo.find_newest_other(
                user_id=user_id, exclude_profile_id=profile_id
            )
            if replacement is not None:
                await self._repo.set_primary(
                    profile_id=replacement.id, user_id=user_id
                )
        return True

    async def set_primary(
        self, *, profile_id: str, user_id: str
    ) -> ProfileResponse | None:
        """Mark a profile as primary. Returns None if not found or not owned."""
        return await self._repo.set_primary(
            profile_id=profile_id, user_id=user_id
        )

    async def get_primary(self, *, user_id: str) -> ProfileResponse | None:
        """Return the primary profile for the user, or None if no primary exists."""
        return await self._repo.find_primary(user_id=user_id)


