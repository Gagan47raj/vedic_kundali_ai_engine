"""Interpretation service: cache + verification overlay.

- get(): returns the cached interpretation (building it on first use, or
  when the birth data / engine version changed / the "current" period moved
  on), with the user's verification answers merged in.
- verify(): store "Did this happen?" for one past/present period.
- milestones_for_prompt(): short grounded lines for the AI chat prompt.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any

from app.repositories.interpretation_repo import InterpretationRepository
from app.services import interpretation_data as D
from app.services.interpretation_engine import (
    build_interpretation,
    collect_period_ids,
)
from app.services.kundali_snapshot_service import (
    KundaliSnapshotService,
    birth_fingerprint,
)
from app.services.profile_service import ProfileService

logger = logging.getLogger(__name__)

MAX_NOTE_CHARS = 300


class InterpretationNotFound(LookupError):
    """Profile or period does not exist for this user."""


class InvalidVerification(ValueError):
    """Verification requested for a period that has not happened yet."""


def _aware(value: Any) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _walk(items: list[dict]):
    for it in items:
        yield it
        yield from _walk(it["children"])


def refresh_phases(timeline: list[dict], now: datetime) -> None:
    """Re-derive past/present/future from the stored dates (cheap)."""
    for it in _walk(timeline):
        start, end = _aware(it["start"]), _aware(it["end"])
        it["phase"] = (
            "past" if end <= now else "future" if start > now else "present"
        )


def _timeline_is_current(timeline: list[dict]) -> bool:
    """The detailed (Pratyantardasha) view must belong to today's Antardasha."""
    for md in timeline:
        for ad in md["children"]:
            has_children = bool(ad["children"])
            if ad["phase"] == "present" and not has_children:
                return False
            if ad["phase"] != "present" and has_children:
                return False
    return True


def clean_note(note: str | None) -> str | None:
    if note is None:
        return None
    note = re.sub(r"\s+", " ", note).strip()
    return note[:MAX_NOTE_CHARS] or None


class InterpretationService:
    def __init__(
        self,
        *,
        repo: InterpretationRepository,
        profile_service: ProfileService,
        snapshot_service: KundaliSnapshotService,
    ) -> None:
        self._repo = repo
        self._profiles = profile_service
        self._snapshots = snapshot_service

    # -- build / cache ----------------------------------------------

    async def _build(self, profile, *, user_id: str, now: datetime) -> dict:
        snap = await self._snapshots.get_or_build(
            profile_id=profile.id, user_id=user_id
        )
        if snap is None:
            raise InterpretationNotFound(profile.id)
        data = build_interpretation(
            profile_id=profile.id,
            birth_datetime=profile.utc_birth_datetime,
            d1=snap.d1,
            dasha_tree=snap.dasha_tree,
            shadbala=snap.shadbala,
            vimsopaka=snap.vimsopaka_bala,
            avastha=snap.avastha,
            now=now,
        )
        await self._repo.upsert(
            profile_id=profile.id,
            user_id=user_id,
            data=data,
            birth_fingerprint=birth_fingerprint(profile),
            engine_version=D.ENGINE_VERSION,
        )
        return data

    async def get(
        self, *, profile_id: str, user_id: str, force: bool = False
    ) -> dict:
        profile = await self._profiles.get_profile(
            profile_id=profile_id, user_id=user_id
        )
        if profile is None:
            raise InterpretationNotFound(profile_id)

        now = datetime.now(timezone.utc)
        doc = None if force else await self._repo.find(
            profile_id=profile_id, user_id=user_id
        )
        data: dict | None = None
        if (
            doc is not None
            and doc.get("engine_version") == D.ENGINE_VERSION
            and doc.get("birth_fingerprint") == birth_fingerprint(profile)
        ):
            data = doc["data"]
            refresh_phases(data["timeline"], now)
            if not _timeline_is_current(data["timeline"]):
                data = None
        if data is None:
            data = await self._build(profile, user_id=user_id, now=now)
        return await self._with_verifications(data, profile_id, user_id)

    async def _with_verifications(
        self, data: dict, profile_id: str, user_id: str
    ) -> dict:
        answers = {
            v["period_id"]: v
            for v in await self._repo.list_verifications(
                profile_id=profile_id, user_id=user_id
            )
        }
        out = dict(data)
        # shallow-copy the timeline tree so the cached dict is not mutated
        def clone(items: list[dict]) -> list[dict]:
            res = []
            for it in items:
                c = dict(it)
                v = answers.get(c["period_id"])
                c["verified_by_user"] = v["verified"] if v else None
                c["user_note"] = v.get("note") if v else None
                c["children"] = clone(it["children"])
                res.append(c)
            return res

        out["timeline"] = clone(data["timeline"])
        return out

    # -- verification -----------------------------------------------

    async def verify(
        self,
        *,
        profile_id: str,
        user_id: str,
        period_id: str,
        verified: bool | None,
        note: str | None,
    ) -> dict:
        data = await self.get(profile_id=profile_id, user_id=user_id)
        found = next(
            (p for p in _walk(data["timeline"]) if p["period_id"] == period_id),
            None,
        )
        if found is None:
            raise InterpretationNotFound(period_id)
        if found["phase"] == "future":
            raise InvalidVerification(
                "Only periods that have started can be verified."
            )
        snapshot = {
            "level": found["level"],
            "lord": found["lord"],
            "parent_lord": (found.get("facts") or {}).get("parent"),
            "start": found["start"][:10],
            "end": found["end"][:10],
            "age_from": found["age_from"],
            "age_to": found["age_to"],
            "headline": found["headline"],
            "tags": [t["label"] for t in found.get("tags", [])],
        }
        doc = await self._repo.set_verification(
            profile_id=profile_id,
            user_id=user_id,
            period_id=period_id,
            verified=verified,
            note=clean_note(note),
            period=snapshot,
        )
        return {
            "period_id": period_id,
            "verified_by_user": doc.get("verified"),
            "user_note": doc.get("note"),
        }

    # -- AI chat grounding ------------------------------------------

    async def milestones_for_prompt(
        self, *, profile_id: str, user_id: str, limit: int = 12
    ) -> list[str]:
        """Short lines about periods the user confirmed / denied.

        Notes are user-written text: they are collapsed to one line and
        capped, and the prompt marks the whole block as user-provided data.
        """
        rows = await self._repo.list_verifications(
            profile_id=profile_id, user_id=user_id
        )
        rows = [r for r in rows if r.get("verified") is not None]
        rows.sort(key=lambda r: r.get("period", {}).get("start", ""))
        lines: list[str] = []
        for r in rows[:limit]:
            p = r.get("period", {})
            verdict = "HAPPENED" if r["verified"] else "DID NOT happen"
            tags = ", ".join(p.get("tags", [])) or "no specific tag"
            label = f"{p.get('lord', '?').title()} {p.get('level', '')}".strip()
            line = (
                f"{p.get('start')} to {p.get('end')} "
                f"(age {p.get('age_from')}-{p.get('age_to')}), {label} "
                f"[{tags}]: user says it {verdict}"
            )
            if r.get("note"):
                line += f'. Note: "{clean_note(r["note"])}"'
            lines.append(line)
        return lines
