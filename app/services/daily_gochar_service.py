"""Daily Gochar service: compute snapshot, call the LLM at most once per profile per day, cache.

Rules
-----
* Cache key: (profile_id, local date in the profile's timezone).
* A successful LLM insight is cached for the whole day: the model is never
  called again for that profile and date.
* If the LLM is disabled / down / returns unusable text, a deterministic
  template card is returned and cached with a retry time (15 minutes), so
  a down Ollama is not hammered and the card recovers on its own.
* Two simultaneous requests for the same key share one generation (lock).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.ai_engine.llm.base import LLMProvider
from app.repositories.daily_gochar_repo import DailyGocharRepository
from app.schemas.daily_gochar import DailyGocharResponse
from app.domain.ephemeris.adapter import sidereal_graha_positions, utc_datetime_to_jd
from app.services import daily_gochar as G
from app.services.career_checker import _Career
from app.services.interpretation_engine import _Ctx
from app.services.kundali_snapshot_service import KundaliSnapshotService, birth_fingerprint
from app.services.profile_service import ProfileService
from app.services.sun_times import PolarDayError, day_times
from app.services.timing_services import TimingNotFound

log = logging.getLogger(__name__)
LLM_TEMPERATURE = 0.25
LLM_MAX_TOKENS = 500
RETRY_AFTER = timedelta(minutes=15)


class DailyGocharService:
    def __init__(self, *, repo: DailyGocharRepository, profile_service: ProfileService,
                 snapshot_service: KundaliSnapshotService, llm: LLMProvider | None) -> None:
        self._repo, self._profiles, self._snapshots, self._llm = repo, profile_service, snapshot_service, llm
        self._locks: dict[tuple[str, str], asyncio.Lock] = {}

    async def get(self, *, profile_id: str, user_id: str, now: datetime | None = None) -> DailyGocharResponse:
        profile = await self._profiles.get_profile(profile_id=profile_id, user_id=user_id)
        if profile is None:
            raise TimingNotFound(profile_id)
        now = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(profile.timezone))
        day = now.date()
        key = (profile_id, day.isoformat())
        fp = birth_fingerprint(profile)

        def fresh(doc) -> bool:
            if not doc or doc.get("engine_version") != G.ENGINE_VERSION or doc.get("birth_fingerprint") != fp:
                return False
            if doc.get("insight_source") == "llm":
                return True
            ra = doc.get("retry_after")
            return bool(ra and now.astimezone(timezone.utc) < ra.astimezone(timezone.utc))

        doc = await self._repo.find(profile_id=profile_id, user_id=user_id, day=day.isoformat())
        if fresh(doc):
            return DailyGocharResponse.model_validate(doc["data"])

        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            doc = await self._repo.find(profile_id=profile_id, user_id=user_id, day=day.isoformat())
            if fresh(doc):
                return DailyGocharResponse.model_validate(doc["data"])
            data, source = await self._generate(profile, profile_id, user_id, day, now)
            record = {"engine_version": G.ENGINE_VERSION, "birth_fingerprint": fp,
                      "insight_source": source, "data": data}
            if source != "llm":
                record["retry_after"] = now.astimezone(timezone.utc) + RETRY_AFTER
            await self._repo.upsert(profile_id=profile_id, user_id=user_id, day=day.isoformat(), doc=record)
        # drop old locks so the dict cannot grow without bound
        for k in [k for k in self._locks if k[1] != day.isoformat()]:
            self._locks.pop(k, None)
        return DailyGocharResponse.model_validate(data)

    async def _generate(self, profile, profile_id, user_id, day, now):
        snap = await self._snapshots.get_or_build(profile_id=profile_id, user_id=user_id)
        if snap is None:
            raise TimingNotFound(profile_id)
        ctx = _Ctx(d1=snap.d1, shadbala=None, vimsopaka=None, avastha=None)
        natal = {p: {"longitude": v.longitude, "sign_index": v.sign_index, "house": v.house_number}
                 for p, v in ctx.planets.items()}
        # Panchang is taken at local sunrise (the traditional "panchang of the day");
        # noon if the Sun does not rise (polar). Swiss Ephemeris is per-thread: stay on this thread.
        try:
            as_of = day_times(day, profile.latitude, profile.longitude, profile.timezone).sunrise
        except PolarDayError:
            as_of = datetime(day.year, day.month, day.day, 12, tzinfo=ZoneInfo(profile.timezone))
        positions = sidereal_graha_positions(utc_datetime_to_jd(as_of.astimezone(timezone.utc)))
        active = _Career._active(snap.dasha_tree, now)
        s = G.build_snapshot(natal=natal, asc_sign=ctx.asc_sign, transit_positions=positions,
                             as_of=as_of, local_date=day,
                             dasha={"mahadasha": active["maha"], "antardasha": active["antar"]})
        llm_out = await self._call_llm(s)
        insight = G.merge_insight(llm_out, s)
        source = "llm" if llm_out and "en" in llm_out else "template"
        data = {
            "profile_id": profile_id, "date": day.isoformat(), "timezone": profile.timezone,
            "as_of": s["as_of"], "panchang": s["panchang"], "moon": s["moon"],
            "transits": s["transits"], "conjunctions": s["conjunctions"], "aspects": s["aspects"],
            "dasha": s["dasha"], "highlights": s["highlights"], "insight": insight,
            "insight_source": source,
            "ask_ai": {"question": "What does today's transit mean for me, and what should I focus on?",
                       "context": {"type": "daily_gochar", **G.compact_for_llm(s)}},
        }
        return data, source

    async def _call_llm(self, s):
        if self._llm is None:
            return None
        try:
            resp = await self._llm.generate(messages=G.build_messages(G.compact_for_llm(s)),
                                            temperature=LLM_TEMPERATURE, max_tokens=LLM_MAX_TOKENS)
        except Exception as exc:  # noqa: BLE001 - LLM is optional; the card must still render
            log.warning("daily gochar LLM failed: %s", type(exc).__name__)
            return None
        return G.parse_llm(resp.text)
