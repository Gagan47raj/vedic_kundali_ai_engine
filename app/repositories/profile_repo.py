"""Profile repository: MongoDB access for the profiles collection.

Every method that reads, updates, or deletes a profile requires both
profile_id and user_id to enforce tenant isolation.
"""

from datetime import date, datetime, time, timezone as dt_timezone

import secrets

from bson.codec_options import CodecOptions
from pymongo.asynchronous.database import AsyncDatabase

from app.schemas.profile import ProfileResponse


# Read profiles with timezone-aware datetimes. MongoDB stores UTC;
# tz_aware=True attaches UTC tzinfo on read, avoiding manual .replace() calls.
_AWARE_OPTS = CodecOptions(tz_aware=True)


class ProfileRepository:
    """Tenant-scoped access to the profiles collection."""

    def __init__(self, db: AsyncDatabase) -> None:
        self._collection = db.profiles.with_options(codec_options=_AWARE_OPTS)

    @staticmethod
    def _generate_profile_id() -> str:
        return f"prof_{secrets.token_urlsafe(16)}"

    def _doc_to_response(self, doc: dict) -> ProfileResponse:
        """Convert a MongoDB document to ProfileResponse.

        Assumes doc was read with tz_aware=True; datetimes are aware.
        date_of_birth and time_of_birth are stored as BSON Date and string
        respectively; they are reconstructed from the stored fields.
        """
        return ProfileResponse(
            id=doc["profile_id"],
            user_id=doc["user_id"],
            name=doc["name"],
            date_of_birth=doc["date_of_birth"],
            time_of_birth=doc["time_of_birth"],
            place_of_birth=doc["place_of_birth"],
            latitude=doc["latitude"],
            longitude=doc["longitude"],
            timezone=doc["timezone"],
            utc_birth_datetime=doc["utc_birth_datetime"],
            is_primary=doc.get("is_primary", False),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )

    async def create_profile(
        self,
        *,
        user_id: str,
        name: str,
        date_of_birth: date,
        time_of_birth: time,
        place_of_birth: str,
        latitude: float,
        longitude: float,
        timezone: str,
        utc_birth_datetime: datetime,
    ) -> ProfileResponse:
        """Insert a new profile scoped to user_id.

        utc_birth_datetime must be timezone-aware (UTC). The caller (service
        layer, Phase 2.9) is responsible for the local-to-UTC conversion.
        """
        now = datetime.now(dt_timezone.utc)
        profile_id = self._generate_profile_id()

        # Store date_of_birth as a BSON Date at UTC midnight. The precise
        # moment is captured in utc_birth_datetime; date_of_birth is for
        # display and filtering only.
        dob_dt = datetime.combine(date_of_birth, time.min, tzinfo=dt_timezone.utc)

        # Store time_of_birth as a string. MongoDB has no time-only type.
        time_str = time_of_birth.isoformat()

        doc = {
            "profile_id": profile_id,
            "user_id": user_id,
            "name": name,
            "date_of_birth": dob_dt,
            "time_of_birth": time_str,
            "place_of_birth": place_of_birth,
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone,
            "utc_birth_datetime": utc_birth_datetime,
            "is_primary": False,
            "created_at": now,
            "updated_at": now,
        }
        result = await self._collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return self._doc_to_response(doc)

    async def find_by_id(
        self, *, profile_id: str, user_id: str
    ) -> ProfileResponse | None:
        """Return the profile only if it belongs to user_id. Tenant isolation enforced here."""
        doc = await self._collection.find_one(
            {"profile_id": profile_id, "user_id": user_id}
        )
        if doc is None:
            return None
        return self._doc_to_response(doc)

    async def list_by_user(
        self, *, user_id: str, skip: int = 0, limit: int = 50
    ) -> tuple[int, list[ProfileResponse]]:
        """Return (total_count, page) of profiles for the given user.

        Sorted by created_at descending (newest first).
        """
        total = await self._collection.count_documents({"user_id": user_id})
        cursor = (
            self._collection.find({"user_id": user_id})
            .sort("created_at", -1)
            .skip(skip)
            .limit(limit)
        )
        items = [self._doc_to_response(doc) async for doc in cursor]
        return total, items

    
    async def update_profile(
        self,
        *,
        profile_id: str,
        user_id: str,
        updates: dict,
    ) -> ProfileResponse | None:
        """Apply updates to a profile scoped to user_id.

        The updates dict must already be validated and contain only allowed
        fields. Returns the updated profile, or None if not found.
        """
        if not updates:
            return await self.find_by_id(
                profile_id=profile_id,
                user_id=user_id,
            )

        # Avoid modifying the caller's dictionary.
        updates = updates.copy()

        # Convert Python date to BSON-compatible datetime at UTC midnight.
        # Keep the same storage convention used by create_profile().
        dob = updates.get("date_of_birth")
        if isinstance(dob, date) and not isinstance(dob, datetime):
            updates["date_of_birth"] = datetime.combine(
                dob,
                time.min,
                tzinfo=dt_timezone.utc,
            )

        # MongoDB does not have a time-only BSON type.
        birth_time = updates.get("time_of_birth")
        if isinstance(birth_time, time):
            updates["time_of_birth"] = birth_time.isoformat()

        updates["updated_at"] = datetime.now(dt_timezone.utc)

        result = await self._collection.find_one_and_update(
            {"profile_id": profile_id, "user_id": user_id},
            {"$set": updates},
            return_document=True,
        )

        if result is None:
            return None

        return self._doc_to_response(result)


    async def delete_profile(self, *, profile_id: str, user_id: str) -> bool:
        """Delete a profile scoped to user_id. Returns True if deleted, False otherwise."""
        result = await self._collection.delete_one(
            {"profile_id": profile_id, "user_id": user_id}
        )
        return result.deleted_count == 1

    async def clear_primary_for_user(self, *, user_id: str) -> None:
        """Unset is_primary on all profiles for a user.

        Used by the service layer before setting a new primary profile.
        """
        await self._collection.update_many(
            {"user_id": user_id, "is_primary": True},
            {"$set": {"is_primary": False, "updated_at": datetime.now(dt_timezone.utc)}},
        )


    async def set_primary(
        self, *, profile_id: str, user_id: str
    ) -> ProfileResponse | None:
        
        from pymongo.errors import DuplicateKeyError

        """Mark a profile as primary, clearing any existing primary for this user.

        Two-step operation: clear existing primary, then set the new one.
        Both steps filter by user_id to prevent cross-tenant mutation.
        """
        # Verify ownership first
        existing = await self.find_by_id(profile_id=profile_id, user_id=user_id)
        if existing is None:
            return None

        await self.clear_primary_for_user(user_id=user_id)

        try:
            result = await self._collection.find_one_and_update(
                {"profile_id": profile_id, "user_id": user_id},
                {"$set": {"is_primary": True, "updated_at": datetime.now(dt_timezone.utc)}},
                return_document=True,
            )
        except DuplicateKeyError:
            # A concurrent request won the race. Retry once.
            await self.clear_primary_for_user(user_id=user_id)
            result = await self._collection.find_one_and_update(
                {"profile_id": profile_id, "user_id": user_id},
                {"$set": {"is_primary": True, "updated_at": datetime.now(dt_timezone.utc)}},
                return_document=True,
            )
        if result is None:
            return None
        return self._doc_to_response(result)

    async def find_primary(self, *, user_id: str) -> ProfileResponse | None:
        """Return the primary profile for the given user, or None if no primary exists."""
        doc = await self._collection.find_one(
            {"user_id": user_id, "is_primary": True}
        )
        if doc is None:
            return None
        return self._doc_to_response(doc)

    async def find_newest_other(
        self, *, user_id: str, exclude_profile_id: str
    ) -> ProfileResponse | None:
        """Return the newest profile for user_id, excluding the given profile_id.

        Used after deletion to promote a replacement primary profile.
        """
        doc = await self._collection.find_one(
            {"user_id": user_id, "profile_id": {"$ne": exclude_profile_id}},
            sort=[("created_at", -1)],
        )
        if doc is None:
            return None
        return self._doc_to_response(doc)