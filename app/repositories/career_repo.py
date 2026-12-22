
"""Career alignment cache (one deterministic document per profile)."""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone
from typing import Any

from bson.codec_options import CodecOptions
from pymongo.asynchronous.database import AsyncDatabase


_AWARE = CodecOptions(tz_aware=True)


def _normalize_mongo_keys(value: Any) -> Any:
    """Recursively convert dictionary keys to strings for BSON compatibility."""
    if isinstance(value, dict):
        return {
            str(key): _normalize_mongo_keys(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [_normalize_mongo_keys(item) for item in value]

    if isinstance(value, tuple):
        return [_normalize_mongo_keys(item) for item in value]

    return value


class CareerRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._docs = db.career_alignments.with_options(codec_options=_AWARE)

    async def find(
        self, *, profile_id: str, user_id: str
    ) -> dict[str, Any] | None:
        return await self._docs.find_one(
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
        engine_version: str,
        dasha_key: str,
    ) -> None:
        doc = {
            "profile_id": profile_id,
            "user_id": user_id,
            "engine_version": engine_version,
            "birth_fingerprint": birth_fingerprint,
            "dasha_key": dasha_key,
            "generated_at": datetime.now(dt_timezone.utc),
            "data": _normalize_mongo_keys(data),
        }

        await self._docs.replace_one(
            {"profile_id": profile_id, "user_id": user_id},
            doc,
            upsert=True,
        )
