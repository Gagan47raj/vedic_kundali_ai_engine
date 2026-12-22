"""Career alignment service: cache + rebuild rules.

The cached document is rebuilt when the engine version or the birth data
changes, or when the running Maha/Antar dasha pair has moved on (the dasha
feeds the scores). Otherwise repeat loads are a single Mongo read.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.repositories.career_repo import CareerRepository
from app.schemas.career import CareerAlignmentResponse
from app.services.career_checker import ENGINE_VERSION, _Career, build_career_alignment
from app.services.kundali_snapshot_service import KundaliSnapshotService, birth_fingerprint
from app.services.profile_service import ProfileService


class CareerNotFound(LookupError):
    """Profile not found for this user."""


def _dasha_key(snap, now: datetime) -> str:
    a = _Career._active(snap.dasha_tree, now)
    return f"{a['maha']}/{a['antar']}"


class CareerService:
    def __init__(self, *, repo: CareerRepository, profile_service: ProfileService,
                 snapshot_service: KundaliSnapshotService) -> None:
        self._repo, self._profiles, self._snapshots = repo, profile_service, snapshot_service

    async def get(self, *, profile_id: str, user_id: str, force: bool = False) -> CareerAlignmentResponse:
        profile = await self._profiles.get_profile(profile_id=profile_id, user_id=user_id)
        if profile is None:
            raise CareerNotFound(profile_id)
        snap = await self._snapshots.get_or_build(profile_id=profile_id, user_id=user_id)
        if snap is None:
            raise CareerNotFound(profile_id)
        now = datetime.now(timezone.utc)
        key = _dasha_key(snap, now)
        fp = birth_fingerprint(profile)
        doc = None if force else await self._repo.find(profile_id=profile_id, user_id=user_id)
        if (doc and doc.get("engine_version") == ENGINE_VERSION
                and doc.get("birth_fingerprint") == fp and doc.get("dasha_key") == key):
            return CareerAlignmentResponse.model_validate(doc["data"])
        data = build_career_alignment(
            profile_id=profile_id, d1=snap.d1, d10=snap.divisional.get("D10"),
            sav=snap.ashtakavarga, shadbala=snap.shadbala, dasha_tree=snap.dasha_tree, now=now,
        )
        await self._repo.upsert(profile_id=profile_id, user_id=user_id, data=data,
                                birth_fingerprint=fp, engine_version=ENGINE_VERSION, dasha_key=key)
        return CareerAlignmentResponse.model_validate(data)
