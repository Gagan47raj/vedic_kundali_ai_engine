"""Sunrise / sunset / Rahu Kaal from the Swiss Ephemeris (offline, deterministic).

Shared by the Muhurat finder and the Hora / Choghadiya timing.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import swisseph as swe

from app.domain.ephemeris.adapter import jd_to_utc_datetime

# Segment (1..8) of the daylight that is Rahu Kaal, by weekday (Mon=0 ... Sun=6).
RAHU_KAAL_SEGMENT = {0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3, 6: 8}


class PolarDayError(ValueError):
    """The Sun does not rise or set on this date at this latitude."""


@dataclass(frozen=True)
class DayTimes:
    day: date
    sunrise: datetime  # tz-aware, local
    sunset: datetime
    next_sunrise: datetime

    @property
    def day_length(self) -> timedelta:
        return self.sunset - self.sunrise

    @property
    def night_length(self) -> timedelta:
        return self.next_sunrise - self.sunset

    def rahu_kaal(self) -> tuple[datetime, datetime]:
        seg = RAHU_KAAL_SEGMENT[self.day.weekday()]
        part = self.day_length / 8
        start = self.sunrise + part * (seg - 1)
        return start, start + part


def _event(jd_start: float, flag: int, lat: float, lng: float) -> float:
    ret, tret = swe.rise_trans(
        jd_start, swe.SUN, flag, (lng, lat, 0.0), 1013.25, 15.0, swe.FLG_SWIEPH
    )
    if ret != 0:
        raise PolarDayError("Sun does not rise/set here on this date")
    return tret[0]


def _jd_of(dt: datetime) -> float:
    u = dt.astimezone(timezone.utc)
    return swe.julday(u.year, u.month, u.day, u.hour + u.minute / 60 + u.second / 3600)


def day_times(day: date, lat: float, lng: float, tz: str) -> DayTimes:
    zone = ZoneInfo(tz)
    jd0 = _jd_of(datetime.combine(day, time(0, 0), tzinfo=zone))
    to_local = lambda jd: jd_to_utc_datetime(jd).astimezone(zone)  # noqa: E731
    rise = _event(jd0, swe.CALC_RISE, lat, lng)
    sset = _event(rise, swe.CALC_SET, lat, lng)
    nxt = _event(sset, swe.CALC_RISE, lat, lng)
    return DayTimes(day, to_local(rise), to_local(sset), to_local(nxt))
