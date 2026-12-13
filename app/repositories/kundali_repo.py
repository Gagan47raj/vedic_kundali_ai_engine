"""Kundali snapshot repository: MongoDB access for `kundali_snapshots`.

One document per profile. It stores the *calculated* chart data (D1,
divisional charts, balas, yogas, doshas, Dasha tree, ...) so the AI engine
can read it back instead of recalculating on every question.

Every method takes both profile_id and user_id (tenant isolation, same
rule as ProfileRepository).
"""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone
from typing import Any

from bson.codec_options import CodecOptions
from pymongo.asynchronous.database import AsyncDatabase

_AWARE_OPTS = CodecOptions(tz_aware=True)


class KundaliSnapshotRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._collection = db.kundali_snapshots.with_options(
            codec_options=_AWARE_OPTS
        )

    async def find(
        self, *, profile_id: str, user_id: str
    ) -> dict[str, Any] | None:
        return await self._collection.find_one(
            {"profile_id": profile_id, "user_id": user_id},
            projection={"_id": 0},
        )

    async def upsert(
        self,
        *,
        profile_id: str,
        user_id: str,
        data: dict[str, Any],
        birth_fingerprint: str,
        schema_version: str,
    ) -> dict[str, Any]:
        """Insert or fully replace the snapshot for this profile."""
        now = datetime.now(dt_timezone.utc)
        doc = {
            "profile_id": profile_id,
            "user_id": user_id,
            "schema_version": schema_version,
            "birth_fingerprint": birth_fingerprint,
            "calculated_at": now,
            "data": data,
        }
        await self._collection.replace_one(
            {"profile_id": profile_id, "user_id": user_id},
            doc,
            upsert=True,
        )
        return doc

    async def delete(self, *, profile_id: str, user_id: str) -> bool:
        result = await self._collection.delete_one(
            {"profile_id": profile_id, "user_id": user_id}
        )
        return result.deleted_count == 1
