"""Muhurat finder: deterministic scoring of time windows.

Factors (max points): Tithi 15, Nakshatra 20 (event specific), Vara 15,
Tarabala 20, Chandrabala 20 = 90, reported as 0-100. Windows that overlap
Rahu Kaal are never offered. A window is scored on its WORST moment
(start / middle / end), so a window where the Moon slips into a poor
nakshatra part-way through is penalised.

Traditional guidance for reflection, not a guarantee.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.domain.ephemeris.adapter import sidereal_graha_positions, utc_datetime_to_jd
from app.domain.ephemeris.types import Graha
from app.domain.veda.nakshatra import NAKSHATRA_NAMES, longitude_to_nakshatra
from app.domain.veda.panchanga.tithi import compute_tithi
from app.services.sun_times import PolarDayError, day_times

EVENT_TYPES = ("business_start", "travel", "purchase", "education", "agreement")
MAX_RANGE_DAYS = 31
WINDOW_MIN = 60
STEP_MIN = 30
TOP_N = 5
MAX_POINTS = 90

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Nakshatra families (0-based index into NAKSHATRA_NAMES)
KSHIPRA = {0, 7, 12}          # Ashwini, Pushya, Hasta: quick results
DHRUVA = {3, 11, 20, 25}      # Rohini, U.Phalguni, U.Ashadha, U.Bhadrapada: lasting
CHARA = {6, 14, 21, 22, 23}   # Punarvasu, Swati, Shravana, Dhanishta, Shatabhisha: movement
MRIDU = {4, 13, 16, 26}       # Mrigashira, Chitra, Anuradha, Revati: gentle
TIKSHNA = {5, 8, 17, 18}      # Ardra, Ashlesha, Jyeshtha, Mula: sharp
UGRA = {1, 9, 10, 19, 24}     # Bharani, Magha, P.Phalguni, P.Ashadha, P.Bhadrapada: fierce

EVENT_NAK = {
    "business_start": KSHIPRA | DHRUVA | MRIDU,
    "travel": CHARA | KSHIPRA | MRIDU,
    "purchase": KSHIPRA | DHRUVA | MRIDU,
    "education": KSHIPRA | MRIDU | CHARA,
    "agreement": DHRUVA | MRIDU | KSHIPRA,
}
# Weekdays: Mon=0 ... Sun=6
EVENT_VARA_GOOD = {
    "business_start": {0, 2, 3, 4},
    "travel": {0, 2, 3, 4},
    "purchase": {0, 2, 3, 4},
    "education": {2, 3, 4},
    "agreement": {0, 2, 3, 4},
}
VARA_AVOID = {1}  # Tuesday is avoided for all five events
EVENT_LABEL = {
    "business_start": "Starting a business", "travel": "Travel", "purchase": "Purchase",
    "education": "Education / learning", "agreement": "Agreement / contract",
}
TARA_NAMES = {1: "Janma", 2: "Sampat", 3: "Vipat", 4: "Kshema", 5: "Pratyak",
              6: "Sadhaka", 7: "Naidhana", 8: "Mitra", 9: "Ati-mitra"}
GOOD_TARA = {2, 4, 6, 8, 9}
BAD_TARA = {3, 5, 7}
GOOD_CHANDRA = {1, 3, 6, 7, 10, 11}
MID_CHANDRA = {2, 5, 9}
DISCLAIMER = (
    "Muhurat guidance is traditional and meant to help you choose between options. "
    "Do not delay urgent or important matters only for an auspicious time."
)


def _ord(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def tithi_class(n: int) -> tuple[str, int]:
    """(name, points) of the tithi family. n is 1..30."""
    if n == 30:
        return "Amavasya", 0
    k = (n - 1) % 15 + 1
    if k in (4, 9, 14):
        return "Rikta", 0
    if k in (5, 10, 15):
        return "Purna", 15
    if k in (3, 8, 13):
        return "Jaya", 13
    if k in (2, 7, 12):
        return "Bhadra", 12
    return "Nanda", 10


def tara_for(natal_nak: int, transit_nak: int) -> tuple[int, str]:
    count = (transit_nak - natal_nak) % 27 + 1
    tara = (count - 1) % 9 + 1
    return tara, TARA_NAMES[tara]


def chandra_house(natal_moon_sign: int, transit_moon_sign: int) -> int:
    return (transit_moon_sign - natal_moon_sign) % 12 + 1


class _Moments:
    """Moon / Sun lookups cached per grid instant."""

    def __init__(self) -> None:
        self._c: dict[datetime, tuple[float, float]] = {}

    def at(self, dt: datetime) -> tuple[float, float]:
        key = dt.astimezone(timezone.utc)
        if key not in self._c:
            pos = sidereal_graha_positions(utc_datetime_to_jd(key))
            self._c[key] = (pos[Graha.SUN].longitude, pos[Graha.MOON].longitude)
        return self._c[key]


def score_moment(*, event: str, dt: datetime, sun: float, moon: float,
                 natal_nak: int, natal_sign: int) -> dict[str, Any]:
    tithi = compute_tithi(sun, moon)
    nk = longitude_to_nakshatra(moon)
    tclass, tpts = tithi_class(tithi.tithi_number)
    if nk.nakshatra_index in EVENT_NAK[event]:
        npts, nnote, ntone = 20, "favourable for this event", "good"
    elif nk.nakshatra_index in TIKSHNA | UGRA:
        npts, nnote, ntone = 0, "sharp/fierce nakshatra, best avoided", "bad"
    else:
        npts, nnote, ntone = 10, "neutral for this event", "warn"
    wd = dt.weekday()
    if wd in VARA_AVOID:
        vpts, vtone = 2, "bad"
    elif wd in EVENT_VARA_GOOD[event]:
        vpts, vtone = 15, "good"
    else:
        vpts, vtone = 8, "warn"
    tara_no, tara = tara_for(natal_nak, nk.nakshatra_index)
    tapts = 20 if tara_no in GOOD_TARA else 0 if tara_no in BAD_TARA else 8
    ch = chandra_house(natal_sign, int(moon // 30))
    cpts = 20 if ch in GOOD_CHANDRA else 12 if ch in MID_CHANDRA else 0
    return {
        "total": tpts + npts + vpts + tapts + cpts,
        "nakshatra": nk.nakshatra_name,
        "chips": [
            {"label": f"{tclass} tithi ({tithi.paksha} {tithi.tithi_name})", "tone": "good" if tpts >= 12 else "warn" if tpts else "bad"},
            {"label": f"{nk.nakshatra_name}: {nnote}", "tone": ntone},
            {"label": WEEKDAYS[wd], "tone": vtone},
            {"label": f"Tarabala: {tara}", "tone": "good" if tara_no in GOOD_TARA else "bad" if tara_no in BAD_TARA else "warn"},
            {"label": f"Chandrabala: Moon {_ord(ch)} from natal Moon", "tone": "good" if ch in GOOD_CHANDRA else "warn" if ch in MID_CHANDRA else "bad"},
        ],
    }


def find_muhurats(*, event_type: str, start_date: date, end_date: date, lat: float,
                  lng: float, tz: str, natal_moon_longitude: float,
                  now: datetime | None = None) -> dict[str, Any]:
    if event_type not in EVENT_TYPES:
        raise ValueError(f"event_type must be one of {EVENT_TYPES}")
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")
    if (end_date - start_date).days + 1 > MAX_RANGE_DAYS:
        raise ValueError(f"Date range is limited to {MAX_RANGE_DAYS} days")

    natal_nak = longitude_to_nakshatra(natal_moon_longitude).nakshatra_index
    natal_sign = int(natal_moon_longitude // 30)
    moments = _Moments()
    candidates: list[dict[str, Any]] = []
    skipped: list[str] = []

    day = start_date
    while day <= end_date:
        try:
            dt_ = day_times(day, lat, lng, tz)
        except PolarDayError:
            skipped.append(day.isoformat())
            day += timedelta(days=1)
            continue
        rk_s, rk_e = dt_.rahu_kaal()
        t = dt_.sunrise.replace(second=0, microsecond=0)
        t += timedelta(minutes=(-t.minute) % STEP_MIN)  # round up to :00 / :30
        if t < dt_.sunrise:
            t += timedelta(minutes=STEP_MIN)
        while t + timedelta(minutes=WINDOW_MIN) <= dt_.sunset:
            w_end = t + timedelta(minutes=WINDOW_MIN)
            usable = (now is None or w_end > now) and not (t < rk_e and w_end > rk_s)
            if usable:
                pts = []
                for p in (t, t + (w_end - t) / 2, w_end):
                    s, m = moments.at(p)
                    pts.append(score_moment(event=event_type, dt=t, sun=s, moon=m,
                                            natal_nak=natal_nak, natal_sign=natal_sign))
                worst = min(pts, key=lambda r: r["total"])
                mid = pts[1]
                chips = list(mid["chips"])
                if worst["total"] < mid["total"]:
                    chips.append({"label": "Moon changes nakshatra/tithi inside this window", "tone": "warn"})
                chips.append({"label": f"Clear of Rahu Kaal ({rk_s:%H:%M}-{rk_e:%H:%M})", "tone": "good"})
                candidates.append({
                    "date": day.isoformat(),
                    "weekday": WEEKDAYS[day.weekday()],
                    "start_time": t.isoformat(),
                    "end_time": w_end.isoformat(),
                    "score": round(worst["total"] / MAX_POINTS * 100),
                    "reason": "; ".join(c["label"] for c in chips if c["tone"] == "good") or "Acceptable window",
                    "chips": chips,
                    "rahu_kaal": {"start": rk_s.isoformat(), "end": rk_e.isoformat()},
                })
            t += timedelta(minutes=STEP_MIN)
        day += timedelta(days=1)

    candidates.sort(key=lambda c: (-c["score"], c["start_time"]))
    top: list[dict[str, Any]] = []

    def _free(c: dict[str, Any]) -> bool:
        cs, ce = datetime.fromisoformat(c["start_time"]), datetime.fromisoformat(c["end_time"])
        return all(
            ce <= datetime.fromisoformat(o["start_time"]) or cs >= datetime.fromisoformat(o["end_time"])
            for o in top
        )

    # Pass 1: at most one window per day, so the five results are spread out.
    # Pass 2 (only if the range is short): fill the remaining slots.
    used_days: set[str] = set()
    for c in candidates:
        if len(top) < TOP_N and c["date"] not in used_days and _free(c):
            top.append(c)
            used_days.add(c["date"])
    for c in candidates:
        if len(top) < TOP_N and c not in top and _free(c):
            top.append(c)
    top.sort(key=lambda c: (-c["score"], c["start_time"]))
    return {
        "event_type": event_type,
        "event_label": EVENT_LABEL[event_type],
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "lat": lat, "lng": lng, "timezone": tz,
        "natal_moon_nakshatra": NAKSHATRA_NAMES[natal_nak],
        "windows": top,
        "skipped_dates": skipped,
        "disclaimer": DISCLAIMER,
    }
