"""Interpretation repository: MongoDB access for the interpretation panel.

Two collections:

- `interpretations`: one cached, deterministic document per profile.
  It is pure calculation output and can be rebuilt at any time.
- `interpretation_verifications`: the user's "Did this happen?" answers.
  Kept separate so rebuilding the cached document never erases them.

Every method takes both profile_id and user_id (tenant isolation).
"""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone
from typing import Any

from bson.codec_options import CodecOptions
from pymongo.asynchronous.database import AsyncDatabase

_AWARE = CodecOptions(tz_aware=True)


class InterpretationRepository:
    def __init__(self, db: AsyncDatabase) -> None:
        self._docs = db.interpretations.with_options(codec_options=_AWARE)
        self._verif = db.interpretation_verifications.with_options(
            codec_options=_AWARE
        )

    # -- cached interpretation ---------------------------------------

    async def find(self, *, profile_id: str, user_id: str) -> dict[str, Any] | None:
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
    ) -> dict[str, Any]:
        doc = {
            "profile_id": profile_id,
            "user_id": user_id,
            "engine_version": engine_version,
            "birth_fingerprint": birth_fingerprint,
            "generated_at": datetime.now(dt_timezone.utc),
            "data": data,
        }
        await self._docs.replace_one(
            {"profile_id": profile_id, "user_id": user_id}, doc, upsert=True
        )
        return doc

    async def delete(self, *, profile_id: str, user_id: str) -> None:
        await self._docs.delete_one({"profile_id": profile_id, "user_id": user_id})

    # -- verifications ----------------------------------------------

    async def list_verifications(
        self, *, profile_id: str, user_id: str
    ) -> list[dict[str, Any]]:
        cursor = self._verif.find(
            {"profile_id": profile_id, "user_id": user_id},
            projection={"_id": 0},
        )
        return await cursor.to_list(length=1000)

    async def set_verification(
        self,
        *,
        profile_id: str,
        user_id: str,
        period_id: str,
        verified: bool | None,
        note: str | None,
        period: dict[str, Any],
    ) -> dict[str, Any]:
        """Upsert one answer. `verified=None` clears it."""
        key = {"profile_id": profile_id, "user_id": user_id, "period_id": period_id}
        if verified is None and not note:
            await self._verif.delete_one(key)
            return {**key, "verified": None, "note": None}
        doc = {
            **key,
            "verified": verified,
            "note": note,
            "period": period,
            "updated_at": datetime.now(dt_timezone.utc),
        }
        await self._verif.replace_one(key, doc, upsert=True)
        return doc

    async def delete_verifications(self, *, profile_id: str, user_id: str) -> None:
        await self._verif.delete_many({"profile_id": profile_id, "user_id": user_id})
