"""Services for the Upay list and the Muhurat finder (no persistence needed:
both are cheap, deterministic and depend on 'today' or on user-chosen inputs).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.domain.ephemeris.adapter import sidereal_graha_positions, utc_datetime_to_jd
from app.domain.ephemeris.types import Graha
from app.schemas.intraday import IntradayResponse
from app.schemas.muhurat import MuhuratRequest, MuhuratResponse, UpayResponse
from app.services.career_checker import _Career
from app.services.interpretation_engine import _Ctx, _shadbala_entry
from app.services.kundali_snapshot_service import KundaliSnapshotService
from app.services.intraday_timing import Personal, build_intraday
from app.services.muhurat_engine import find_muhurats
from app.services.profile_service import ProfileService
from app.services.remedies import collect_upay
from app.services.sun_times import PolarDayError, day_times


class TimingNotFound(LookupError):
    """Profile not found for this user."""


class TimingInputError(ValueError):
    """Bad user input (e.g. polar location)."""


class UpayService:
    def __init__(self, *, profile_service: ProfileService, snapshot_service: KundaliSnapshotService) -> None:
        self._profiles, self._snapshots = profile_service, snapshot_service

    async def get(self, *, profile_id: str, user_id: str, now: datetime | None = None) -> UpayResponse:
        snap = await self._snapshots.get_or_build(profile_id=profile_id, user_id=user_id)
        if snap is None:
            raise TimingNotFound(profile_id)
        now = now or datetime.now(timezone.utc)
        ctx = _Ctx(d1=snap.d1, shadbala=snap.shadbala, vimsopaka=None, avastha=None)
        ratios = {}
        for p in ("SUN", "MOON", "MARS", "MERCURY", "JUPITER", "VENUS", "SATURN"):
            e = _shadbala_entry(ctx, p)
            ratios[p] = e["ratio"] if e else None
        moon_sign = ctx.planets["MOON"].sign_index
        sat = sidereal_graha_positions(utc_datetime_to_jd(now))[Graha.SATURN].longitude
        saturn_from_moon = (int(sat // 30) - moon_sign) % 12 + 1
        active = _Career._active(snap.dasha_tree, now)
        lords = {l: list(ctx.owned.get(l, [])) for l in {active["maha"], active["antar"]} if l}
        data = collect_upay(
            doshas=[d.model_dump() for d in snap.doshas.doshas],
            shadbala_ratios=ratios, saturn_from_moon=saturn_from_moon, dasha_lords=lords,
        )
        return UpayResponse(profile_id=profile_id, **data)


class MuhuratService:
    def __init__(self, *, profile_service: ProfileService, snapshot_service: KundaliSnapshotService) -> None:
        self._profiles, self._snapshots = profile_service, snapshot_service

    async def find(self, *, profile_id: str, user_id: str, req: MuhuratRequest,
                   now: datetime | None = None) -> MuhuratResponse:
        profile = await self._profiles.get_profile(profile_id=profile_id, user_id=user_id)
        if profile is None:
            raise TimingNotFound(profile_id)
        snap = await self._snapshots.get_or_build(profile_id=profile_id, user_id=user_id)
        if snap is None:
            raise TimingNotFound(profile_id)
        moon = {k.upper(): v for k, v in snap.d1.planets.items()}["MOON"].longitude
        lat = req.lat if req.lat is not None else profile.latitude
        lng = req.lng if req.lng is not None else profile.longitude
        try:
            # Not run in a thread pool: Swiss Ephemeris keeps its path / state per
            # thread, and it is only configured on the event-loop thread. The
            # whole 31-day search takes ~0.2 s.
            data = find_muhurats(
                event_type=req.event_type, start_date=req.start_date,
                end_date=req.end_date, lat=lat, lng=lng, tz=profile.timezone,
                natal_moon_longitude=moon, now=now or datetime.now(timezone.utc),
            )
        except PolarDayError as exc:  # pragma: no cover
            raise TimingInputError(str(exc)) from exc
        return MuhuratResponse.model_validate(data)


class IntradayService:
    """Hora + Choghadiya for a date, personalised. Computed live (cheap)."""

    def __init__(self, *, profile_service: ProfileService, snapshot_service: KundaliSnapshotService) -> None:
        self._profiles, self._snapshots = profile_service, snapshot_service

    async def get(self, *, profile_id: str, user_id: str, day: date | None = None,
                  lat: float | None = None, lng: float | None = None,
                  now: datetime | None = None) -> IntradayResponse:
        profile = await self._profiles.get_profile(profile_id=profile_id, user_id=user_id)
        if profile is None:
            raise TimingNotFound(profile_id)
        snap = await self._snapshots.get_or_build(profile_id=profile_id, user_id=user_id)
        if snap is None:
            raise TimingNotFound(profile_id)
        now = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(profile.timezone))
        day = day or now.date()
        lat = profile.latitude if lat is None else lat
        lng = profile.longitude if lng is None else lng
        ctx = _Ctx(d1=snap.d1, shadbala=None, vimsopaka=None, avastha=None)
        active = _Career._active(snap.dasha_tree, now)
        personal = Personal(
            lagna_lord=ctx.houses[1].house_lord.upper(), maha=active["maha"],
            antar=active["antar"], owned=ctx.owned,
        )
        # Swiss Ephemeris state is per thread: run on the event-loop thread.
        try:
            today = day_times(day, lat, lng, profile.timezone)
            prev = day_times(day - timedelta(days=1), lat, lng, profile.timezone)
        except PolarDayError as exc:
            raise TimingInputError(str(exc)) from exc
        data = build_intraday(day=today, personal=personal, now=now, prev_day=prev)
        return IntradayResponse(profile_id=profile_id, lat=lat, lng=lng, timezone=profile.timezone, **data)
