"""Hora and Choghadiya for one day, personalised to the chart.

Pure + deterministic. Inputs: sunrise/sunset times (see sun_times) and a few
facts about the chart (Lagna lord, running Maha/Antar lords, which houses each
planet owns). No I/O, no LLM.

Hora: 24 slots (12 day + 12 night), each = 1/12 of the daylight (or night),
ruled in the Chaldean order starting with the weekday lord.
Choghadiya: 16 slots (8 day + 8 night) of the 7 standard names (Char is the
same slot some regions call Chal).

Personal score of a planet ruling a slot:
  +3 antardasha lord, +2 mahadasha lord, +2 Lagna lord,
  +2 functional benefic / -2 functional malefic for this ascendant
Hora rating:  >=4 Best, >=2 Good, <=-2 Avoid, else Neutral.
Choghadiya rating: base nature (Amrit 3, Shubh 2, Labh 2, Char 1, Rog -2,
Udveg -2, Kaal -3) + personal score of the Hora ruling its midpoint:
  >=5 Best, >=2 Good, <=-2 Avoid, else Neutral.
A slot whose midpoint falls inside Rahu Kaal is capped at Neutral.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from app.services import interpretation_data as D
from app.services.sun_times import DayTimes

CHALDEAN = ["SUN", "VENUS", "MERCURY", "MOON", "SATURN", "JUPITER", "MARS"]
# weekday (Mon=0..Sun=6) -> lord of the first hora of the day
WEEKDAY_LORD = {0: "MOON", 1: "MARS", 2: "MERCURY", 3: "JUPITER", 4: "VENUS", 5: "SATURN", 6: "SUN"}

CHOG_CYCLE = ["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"]
CHOG_DAY_START = {6: "Udveg", 0: "Amrit", 1: "Rog", 2: "Labh", 3: "Shubh", 4: "Char", 5: "Kaal"}
CHOG_NIGHT_START = {6: "Shubh", 0: "Rog", 1: "Kaal", 2: "Char", 3: "Amrit", 4: "Udveg", 5: "Labh"}
CHOG_NATURE = {
    "Amrit": ("good", 3, "Excellent for almost everything"),
    "Shubh": ("good", 2, "Auspicious: good for starting things and ceremonies"),
    "Labh": ("good", 2, "Gainful: good for business, trade and learning"),
    "Char": ("neutral", 1, "Moving: fine for travel and routine tasks"),
    "Rog": ("bad", -2, "Rog: avoid starting important work"),
    "Udveg": ("bad", -2, "Udveg: anxious energy, avoid big decisions"),
    "Kaal": ("bad", -3, "Kaal: avoid new beginnings"),
}
RATINGS = ("Best", "Good", "Neutral", "Avoid")

# key -> (label, preferred hora lords, latest local hour a window may START)
ACTIVITIES = {
    "meetings": ("Meetings & negotiations", {"MERCURY", "JUPITER", "VENUS", "SUN"}, "day"),
    "deep_work": ("Deep work & study", {"MERCURY", "SATURN", "JUPITER"}, 22),
    "tough_conversations": ("Tough conversations", {"SUN", "MARS", "MERCURY", "JUPITER"}, "day"),
}
ACTIVITY_BONUS = 3
DISCLAIMER = "Hora and Choghadiya are traditional timing aids. Use them as a gentle guide, not a rule."


@dataclass
class Personal:
    lagna_lord: str
    maha: str
    antar: str
    owned: dict[str, list[int]] = field(default_factory=dict)

    def functional(self, planet: str) -> str:
        owns = set(self.owned.get(planet, []))
        if owns & {1, 5, 9}:
            return "benefic"
        if owns & {6, 8, 12, 3, 11}:
            return "malefic"
        return "neutral"

    def score(self, planet: str) -> tuple[int, list[str]]:
        s, why = 0, []
        if planet == self.antar:
            s += 3; why.append("your running Antardasha lord")
        if planet == self.maha:
            s += 2; why.append("your running Mahadasha lord")
        if planet == self.lagna_lord:
            s += 2; why.append("your Lagna lord")
        f = self.functional(planet)
        if f == "benefic":
            s += 2; why.append("a functional benefic for your ascendant")
        elif f == "malefic":
            s -= 2; why.append("a functional malefic for your ascendant")
        return s, why


def _hora_rating(score: int) -> str:
    return "Best" if score >= 4 else "Good" if score >= 2 else "Avoid" if score <= -2 else "Neutral"


def _chog_rating(score: int) -> str:
    return "Best" if score >= 5 else "Good" if score >= 2 else "Avoid" if score <= -2 else "Neutral"


def _cap(rating: str) -> str:
    return rating if rating in ("Neutral", "Avoid") else "Neutral"


def build_horas(d: DayTimes) -> list[dict[str, Any]]:
    first = CHALDEAN.index(WEEKDAY_LORD[d.day.weekday()])
    out = []
    for i in range(24):
        night = i >= 12
        begin, length, k = (d.sunset, d.night_length, i - 12) if night else (d.sunrise, d.day_length, i)
        # integer-microsecond boundaries: slots are exactly contiguous and cover the whole half
        out.append({"index": i + 1, "period": "night" if night else "day",
                    "lord": CHALDEAN[(first + i) % 7],
                    "start": begin + length * k // 12, "end": begin + length * (k + 1) // 12})
    return out


def build_choghadiyas(d: DayTimes) -> list[dict[str, Any]]:
    wd = d.day.weekday()
    out = []
    for half, start_name, begin, length, step in (
        ("day", CHOG_DAY_START[wd], d.sunrise, d.day_length, 1),
        ("night", CHOG_NIGHT_START[wd], d.sunset, d.night_length, -2),
    ):
        idx = CHOG_CYCLE.index(start_name)
        for k in range(8):
            out.append({"index": k + 1, "period": half, "name": CHOG_CYCLE[(idx + step * k) % 7],
                        "start": begin + length * k // 8, "end": begin + length * (k + 1) // 8})
    return out


def _at(slots: list[dict[str, Any]], t: datetime) -> dict[str, Any] | None:
    return next((s for s in slots if s["start"] <= t < s["end"]), None)


def build_intraday(*, day: DayTimes, personal: Personal, now: datetime,
                   prev_day: DayTimes | None = None) -> dict[str, Any]:
    rk_s, rk_e = day.rahu_kaal()
    horas, chogs = build_horas(day), build_choghadiyas(day)

    def in_rahu(a: datetime, b: datetime) -> bool:
        mid = a + (b - a) / 2
        return rk_s <= mid < rk_e

    for h in horas:
        sc, why = personal.score(h["lord"])
        h.update(score=sc, rating=_hora_rating(sc), reasons=why,
                 functional=personal.functional(h["lord"]))
        h["rahu_kaal"] = in_rahu(h["start"], h["end"])
        if h["rahu_kaal"]:
            h["rating"] = _cap(h["rating"])

    for c in chogs:
        mid = c["start"] + (c["end"] - c["start"]) / 2
        hora = _at(horas, mid) or horas[-1]
        tone, base, note = CHOG_NATURE[c["name"]]
        sc = base + hora["score"]
        c.update(nature=tone, note=note, hora_lord=hora["lord"], score=sc,
                 rating=_chog_rating(sc), reasons=hora["reasons"])
        c["rahu_kaal"] = in_rahu(c["start"], c["end"])
        if c["rahu_kaal"]:
            c["rating"] = _cap(c["rating"])

    # current slot (may belong to the previous night if it is before sunrise)
    cur_h = cur_c = None
    if day.sunrise <= now < day.next_sunrise:
        cur_h, cur_c = _at(horas, now), _at(chogs, now)
    elif prev_day is not None and prev_day.sunrise <= now < prev_day.next_sunrise:
        ph = build_intraday(day=prev_day, personal=personal, now=now)
        current = ph["current_slot"]
        cur_h = current["hora"] and {"_prev": current["hora"]}
        cur_c = current["choghadiya"] and {"_prev": current["choghadiya"]}

    # best windows (1-hour horas), only future ones when looking at today
    pool = [h for h in horas if h["end"] > now] if day.sunrise <= now < day.next_sunrise else horas
    best: dict[str, Any] = {}
    for key, (label, lords, limit) in ACTIVITIES.items():
        scored = []
        for h in pool:
            if h["rahu_kaal"]:
                continue
            if limit == "day" and h["period"] != "day":
                continue
            if isinstance(limit, int) and h["period"] == "night" and (
                    h["start"].hour >= limit or h["start"].hour < 4 or h["start"].day != day.day.day):
                continue
            mid = h["start"] + (h["end"] - h["start"]) / 2
            ch = _at(chogs, mid)
            if ch is None or CHOG_NATURE[ch["name"]][0] == "bad":
                continue
            total = h["score"] + (ACTIVITY_BONUS if h["lord"] in lords else 0) + CHOG_NATURE[ch["name"]][1]
            scored.append((total, h, ch))
        if not scored:
            best[key] = None
            continue
        total, h, ch = max(scored, key=lambda x: (x[0], -x[1]["start"].timestamp()))
        best[key] = {
            "label": label, "start": h["start"].isoformat(), "end": h["end"].isoformat(),
            "hora_lord": h["lord"], "choghadiya": ch["name"], "score": total,
            "why": f"{h['lord'].capitalize()} hora" + (" suits this activity" if h["lord"] in lords else "")
                   + f", {ch['name']} choghadiya"
                   + (f"; {h['lord'].capitalize()} is " + ", ".join(h["reasons"]) if h["reasons"] else ""),
        }

    def ser_h(h):
        return {"index": h["index"], "period": h["period"], "lord": h["lord"],
                "start": h["start"].isoformat(), "end": h["end"].isoformat(),
                "rating": h["rating"], "score": h["score"], "reasons": h["reasons"],
                "functional": h["functional"], "rahu_kaal": h["rahu_kaal"],
                "current": bool(cur_h and cur_h.get("index") == h["index"] and "_prev" not in cur_h and cur_h["period"] == h["period"])}

    def ser_c(c):
        return {"index": c["index"], "period": c["period"], "name": c["name"], "nature": c["nature"],
                "note": c["note"], "hora_lord": c["hora_lord"],
                "start": c["start"].isoformat(), "end": c["end"].isoformat(),
                "rating": c["rating"], "score": c["score"], "reasons": c["reasons"],
                "rahu_kaal": c["rahu_kaal"],
                "current": bool(cur_c and cur_c.get("index") == c["index"] and "_prev" not in cur_c and cur_c["period"] == c["period"])}

    horas_out, chogs_out = [ser_h(h) for h in horas], [ser_c(c) for c in chogs]
    if cur_h and "_prev" in cur_h:
        current = {"hora": cur_h["_prev"], "choghadiya": cur_c["_prev"] if cur_c else None}
    else:
        current = {"hora": next((h for h in horas_out if h["current"]), None),
                   "choghadiya": next((c for c in chogs_out if c["current"]), None)}
    return {
        "date": day.day.isoformat(),
        "weekday": day.day.strftime("%A"),
        "sunrise": day.sunrise.isoformat(), "sunset": day.sunset.isoformat(),
        "next_sunrise": day.next_sunrise.isoformat(),
        "rahu_kaal": {"start": rk_s.isoformat(), "end": rk_e.isoformat()},
        "personal": {"lagna_lord": personal.lagna_lord, "mahadasha": personal.maha,
                     "antardasha": personal.antar,
                     "functional": {p: personal.functional(p) for p in CHALDEAN}},
        "horas": horas_out, "choghadiyas": chogs_out,
        "current_slot": current,
        "best_windows_today": best,
        "disclaimer": DISCLAIMER,
    }
