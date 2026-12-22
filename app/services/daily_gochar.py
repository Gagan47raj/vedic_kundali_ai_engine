"""Daily Gochar: deterministic snapshot + grounded short insight.

Everything astrological is computed in Python (Panchang at local sunrise,
transits against the natal chart, Chandrabala / Tarabala, conjunctions
within an orb, Mars/Jupiter/Saturn aspects, running dasha). Only a compact
JSON snapshot goes to the LLM, which writes four short fields. If the LLM
is unavailable or returns something unusable, a deterministic template
card is used, so the card is never empty.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from typing import Any

from app.domain.ephemeris.types import Graha
from app.domain.veda.nakshatra import longitude_to_nakshatra
from app.domain.veda.panchanga.panchanga import compute_panchanga
from app.domain.veda.sign import SIGN_NAMES
from app.services import interpretation_data as D
from app.services.muhurat_engine import GOOD_CHANDRA, MID_CHANDRA, TARA_NAMES, BAD_TARA, GOOD_TARA, chandra_house, tara_for

ENGINE_VERSION = "1.0"
CONJ_ORB = 3.0
PLANETS = ["SUN", "MOON", "MARS", "MERCURY", "JUPITER", "VENUS", "SATURN", "RAHU", "KETU"]
# Vedic full aspects, as the Nth sign counted from the planet's own sign
ASPECT_HOUSES = {"MARS": (4, 7, 8), "JUPITER": (5, 7, 9), "SATURN": (3, 7, 10)}
VARA_TIP = {  # weekday lord -> (English tip, Hinglish tip)
    "SUN": ("Start the day with 5 minutes of sunlight and take one clear decision.", "Din ki shuruaat 5 minute dhoop se karein aur ek saaf faisla lein."),
    "MOON": ("Keep the evening calm; a short walk or journaling steadies the mind.", "Shaam shaant rakhein; chhoti walk ya journaling se mann sthir rahega."),
    "MARS": ("Channel energy into exercise and pause before reacting.", "Energy ko exercise mein lagayein aur react karne se pehle ruk jayein."),
    "MERCURY": ("Double-check messages and numbers before sending.", "Bhejne se pehle messages aur numbers do baar check karein."),
    "JUPITER": ("Learn something small or thank a teacher or mentor.", "Kuch chhota seekhein ya kisi guru/mentor ka shukriya karein."),
    "VENUS": ("Spend time on a hobby or show care to someone close.", "Kisi hobby ko samay dein ya kisi apne ke liye care dikhayein."),
    "SATURN": ("Finish one pending task patiently; consistency pays off.", "Ek pending kaam dhairya se poora karein; niyamitata ka phal milta hai."),
}
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
FIELDS = ("headline", "focus_area", "caution", "mantra_or_tip")
MAX_LEN = {"headline": 90, "focus_area": 160, "caution": 160, "mantra_or_tip": 160}


def _ord(n: int) -> str:
    return D.ordinal(n)


def _ang(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return min(d, 360 - d)


def build_snapshot(*, natal: dict[str, dict[str, Any]], asc_sign: int, transit_positions: dict[Graha, Any],
                   as_of: datetime, local_date: date, dasha: dict[str, str]) -> dict[str, Any]:
    """Pure function. natal: PLANET -> {longitude, sign_index, house}. transit_positions: Graha -> PlanetPosition."""
    t = {g.name: p for g, p in transit_positions.items()}
    sun, moon = t["SUN"].longitude, t["MOON"].longitude
    pan = compute_panchanga(sun_longitude=sun, moon_longitude=moon, dt=as_of)
    moon_sign = int(moon // 30)
    natal_moon_lon = natal["MOON"]["longitude"]
    natal_nak = longitude_to_nakshatra(natal_moon_lon).nakshatra_index
    tara_no, tara = tara_for(natal_nak, pan.nakshatra.nakshatra_index)
    ch = chandra_house(int(natal_moon_lon // 30), moon_sign)
    moon_house = (moon_sign - asc_sign) % 12 + 1

    transits = []
    for p in PLANETS:
        lon = t[p].longitude
        transits.append({"planet": p, "sign": SIGN_NAMES[int(lon // 30)],
                         "house": (int(lon // 30) - asc_sign) % 12 + 1,
                         "retrograde": t[p].speed_longitude < 0 and p not in ("SUN", "MOON")})

    conj = []
    for tp in PLANETS:
        for npl in PLANETS:
            orb = _ang(t[tp].longitude, natal[npl]["longitude"])
            if orb <= CONJ_ORB:
                conj.append({"transit": tp, "natal": npl, "orb": round(orb, 2), "return": tp == npl})
    conj.sort(key=lambda c: c["orb"])

    aspects = []
    for tp, offs in ASPECT_HOUSES.items():
        tsign = int(t[tp].longitude // 30)
        for off in offs:
            target = (tsign + off - 1) % 12
            if target == asc_sign:
                aspects.append({"from": tp, "to": "LAGNA", "aspect": f"{_ord(off)} aspect"})
            for npl in PLANETS:
                if natal[npl]["sign_index"] == target:
                    aspects.append({"from": tp, "to": npl, "aspect": f"{_ord(off)} aspect"})

    snap = {
        "date": local_date.isoformat(),
        "as_of": as_of.isoformat(),
        "panchang": {
            "vara": pan.vara.vara_name, "vara_lord": pan.vara.ruling_planet.upper(),
            "tithi": f"{pan.tithi.paksha} {pan.tithi.tithi_name}",
            "tithi_number": pan.tithi.tithi_number,
            "nakshatra": pan.nakshatra.nakshatra_name, "nakshatra_pada": pan.nakshatra.pada,
            "yoga": pan.yoga.yoga_name, "karana": pan.karana.karana_name,
        },
        "moon": {
            "sign": SIGN_NAMES[moon_sign], "house_from_lagna": moon_house,
            "house_from_natal_moon": ch,
            "chandrabala": "good" if ch in GOOD_CHANDRA else "mixed" if ch in MID_CHANDRA else "weak",
            "tarabala": TARA_NAMES[tara_no].lower(),
            "tarabala_quality": "good" if tara_no in GOOD_TARA else "weak" if tara_no in BAD_TARA else "mixed",
        },
        "transits": transits,
        "conjunctions": conj,
        "aspects": aspects,
        "dasha": dasha,
    }
    snap["highlights"] = highlights(snap)
    return snap


def highlights(s: dict[str, Any]) -> list[str]:
    m, p = s["moon"], s["panchang"]
    out = [f"Moon transits your {_ord(m['house_from_lagna'])} house ({D.HOUSE_PROFILE[m['house_from_lagna']]['short']})",
           f"Chandrabala {m['chandrabala']} (Moon {_ord(m['house_from_natal_moon'])} from natal Moon), Tarabala {m['tarabala']}"]
    for c in s["conjunctions"][:3]:
        out.append(f"Transit {c['transit'].capitalize()} {'returns to' if c['return'] else 'conjunct natal'} "
                   f"{'' if c['return'] else c['natal'].capitalize() + ' '}within {c['orb']}°".replace("  ", " "))
    sat = [a for a in s["aspects"] if a["from"] in ("JUPITER", "SATURN", "MARS")][:3]
    for a in sat:
        out.append(f"Transit {a['from'].capitalize()} {a['aspect']} on natal {a['to'].capitalize()}")
    return out[:6]


# ---------------------------------------------------------------- insight

def compact_for_llm(s: dict[str, Any]) -> dict[str, Any]:
    """Only what the model needs (keeps the prompt tiny and grounded)."""
    return {
        "date": s["date"], "panchang": s["panchang"], "moon": s["moon"],
        "conjunctions": s["conjunctions"][:3],
        "aspects": [a for a in s["aspects"]][:6],
        "dasha": s["dasha"],
        "slow_transits": [x for x in s["transits"] if x["planet"] in ("JUPITER", "SATURN", "RAHU", "KETU")],
    }


SYSTEM_PROMPT = (
    "You write a short daily insight card for a Vedic astrology app. Use ONLY the facts in the JSON the user sends. "
    "Do not invent planets, houses, dates or yogas. No medical, legal or financial predictions, no fear-mongering. "
    "Be practical and kind. Reply with ONLY a JSON object of this exact shape and nothing else:\n"
    '{"en":{"headline":"","focus_area":"","caution":"","mantra_or_tip":""},'
    '"hinglish":{"headline":"","focus_area":"","caution":"","mantra_or_tip":""}}\n'
    "headline: max 12 words. focus_area, caution, mantra_or_tip: one sentence each, max 25 words. "
    '"en" is English. "hinglish" is Hindi written in ROMAN letters only (like "Aaj kaam par dhyan dein"), never Devanagari script.'
)


def build_messages(compact: dict[str, Any]) -> list[dict[str, str]]:
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "FACTS:\n" + json.dumps(compact, ensure_ascii=False, separators=(",", ":"))}]


def _looping(text: str) -> bool:
    words = text.lower().split()
    return len(words) > 12 and len(set(words)) / len(words) < 0.5


def _clean_block(block: Any, *, roman: bool) -> dict[str, str] | None:
    if not isinstance(block, dict):
        return None
    out = {}
    for f in FIELDS:
        v = block.get(f)
        if not isinstance(v, str) or not v.strip():
            return None
        v = re.sub(r"\s+", " ", v).strip()
        if len(v) > MAX_LEN[f] or _looping(v) or (roman and DEVANAGARI.search(v)):
            return None
        out[f] = v
    return out


def parse_llm(text: str) -> dict[str, dict[str, str]] | None:
    """Extract the JSON object; return {'en':..., 'hinglish':...} with only the valid languages, or None."""
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    res = {}
    en = _clean_block(data.get("en"), roman=True)
    hi = _clean_block(data.get("hinglish"), roman=True)
    if en:
        res["en"] = en
    if hi:
        res["hinglish"] = hi
    return res or None


def fallback_insight(s: dict[str, Any]) -> dict[str, dict[str, str]]:
    m, p = s["moon"], s["panchang"]
    h = m["house_from_lagna"]
    theme = D.HOUSE_PROFILE[h]["short"]
    weak = m["chandrabala"] == "weak" or m["tarabala_quality"] == "weak"
    tip_en, tip_hi = VARA_TIP.get(p["vara_lord"], VARA_TIP["SATURN"])
    return {
        "en": {
            "headline": f"{p['vara']}: Moon in your {_ord(h)} house",
            "focus_area": f"Today's focus leans towards {theme}.",
            "caution": ("Emotions or energy may feel uneven today; avoid big decisions in a rush."
                        if weak else "Supportive Moon today; still, keep your plans realistic."),
            "mantra_or_tip": tip_en,
        },
        "hinglish": {
            "headline": f"{p['vara']}: Moon aapke {_ord(h)} bhav mein",
            "focus_area": f"Aaj ka focus {theme} ki taraf rahega.",
            "caution": ("Aaj mood ya energy upar-neeche ho sakti hai; bade faisle jaldbaazi mein na lein."
                        if weak else "Aaj Moon ka saath achha hai; phir bhi plans realistic rakhein."),
            "mantra_or_tip": tip_hi,
        },
    }


def merge_insight(llm: dict[str, dict[str, str]] | None, s: dict[str, Any]) -> dict[str, Any]:
    fb = fallback_insight(s)
    llm = llm or {}
    return {
        "en": {**(llm.get("en") or fb["en"]), "source": "llm" if "en" in llm else "template"},
        "hinglish": {**(llm.get("hinglish") or fb["hinglish"]), "source": "llm" if "hinglish" in llm else "template"},
    }
