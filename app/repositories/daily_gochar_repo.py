"""Daily Gochar cache: one document per (profile, local date)."""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone
from typing import Any

from bson.codec_options import CodecOptions
from pymongo.asynchronous.database import AsyncDatabase

_AWARE = CodecOptions(tz_aware=True)


class DailyGocharRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._docs = db.daily_gochar.with_options(codec_options=_AWARE)

    async def find(self, *, profile_id: str, user_id: str, day: str) -> dict[str, Any] | None:
        return await self._docs.find_one(
            {"profile_id": profile_id, "user_id": user_id, "date": day}, projection={"_id": 0}
        )

    async def upsert(self, *, profile_id: str, user_id: str, day: str, doc: dict[str, Any]) -> None:
        full = {**doc, "profile_id": profile_id, "user_id": user_id, "date": day,
                "generated_at": datetime.now(dt_timezone.utc)}
        await self._docs.replace_one(
            {"profile_id": profile_id, "date": day}, full, upsert=True
        )
