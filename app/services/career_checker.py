"""Career Alignment engine: Job vs Business vs Freelance.

Pure and deterministic (no I/O, no LLM). Inputs are already-calculated
chart data; the output cites every house, planet and bindu count it used,
so each number can be traced back.

Method (all weights are in WEIGHTS below):
  - house strength  = SAV bindus of the house's sign + dignity and
                      placement of its lord
  - planet strength = Shadbala ratio + dignity
  - dasha fit       = how strongly the running Maha/Antar lords connect to
                      the houses and planets of each path
  - D10 nudge       = small bonus from planets sitting in D10 houses 3/6/7/10/11
The three raw strengths are also normalised to shares that add up to 100.

Traditional indications, not predictions.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.domain.veda.sign import SIGN_LORDS, SIGN_NAMES
from app.schemas.ashtakavarga import SarvashtakavargaResponse
from app.schemas.chart import D1ChartResponse
from app.schemas.dasha import DashaTreeResponse
from app.schemas.divisional import DivisionalChartResponse
from app.schemas.shadbala import ShadbalaResponse
from app.services import interpretation_data as D
from app.services.interpretation_engine import _Ctx, _shadbala_entry

ENGINE_VERSION = "1.0"
SAV_GOOD = 28
SAV_MAX_REF = 35

PATHS = ("job", "business", "freelance")
LABELS = {"job": "Job / Employment", "business": "Business / Partnership",
          "freelance": "Freelance / Independent work"}
PATH_HOUSES = {"job": (6, 10), "business": (7, 10, 11), "freelance": (3, 10, 11)}
PATH_NATURAL = {"job": ("SATURN", "SUN"), "business": ("MERCURY", "VENUS"),
                "freelance": ("RAHU", "MERCURY")}

WEIGHTS = {
    "job": {"h6": 0.40, "saturn": 0.20, "sun": 0.10, "h10": 0.15, "dasha": 0.15},
    "business": {"h7": 0.35, "merc_ven": 0.20, "h10": 0.15, "h11": 0.15, "dasha": 0.15},
    "freelance": {"h3": 0.25, "h10": 0.20, "h11": 0.20, "rahu_merc": 0.20, "dasha": 0.15},
}
D10_BONUS_MAX = 0.08
DUSTHANA = {6, 8, 12}
GOOD_HOUSES = {1, 4, 5, 7, 9, 10}
SPREAD_HYBRID = 5.0  # share points; closer than this = "hybrid"
SPREAD_BALANCED = 8.0  # max-min share below this = "balanced chart"
SOFTMAX_T = 5.0  # strengths sit in a narrow band; this keeps differences visible

DOMAINS = {
    "SUN": ["Government & public administration", "Leadership & management", "Medicine & healthcare"],
    "MOON": ["Hospitality, food & care services", "Public relations & people-facing work", "Nursing & wellness"],
    "MARS": ["Engineering & construction", "Defence, police & security", "Sports, fitness & surgery"],
    "MERCURY": ["Business, trade & sales", "Writing, media & communication", "Accounting, analytics & IT"],
    "JUPITER": ["Teaching, training & consulting", "Law, finance & advisory", "Counselling & publishing"],
    "VENUS": ["Design, arts & entertainment", "Luxury, fashion & beauty", "Hospitality & client relations"],
    "SATURN": ["Operations, manufacturing & logistics", "Real estate, mining & agriculture", "Process-driven & structured corporate roles"],
    "RAHU": ["Technology, startups & innovation", "Foreign trade, import-export & aviation", "Digital media & unconventional fields"],
    "KETU": ["Research, data & technical specialisation", "Spirituality, healing & analysis", "Behind-the-scenes expert roles"],
}

DISCLAIMER = (
    "These are traditional indications drawn from your chart, meant for reflection. "
    "They are not a substitute for career counselling or your own judgement."
)


def _t(p: str) -> str:
    return p.capitalize()


def _ord(n: int) -> str:
    return D.ordinal(n)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _dignity_score(primary: str | None) -> float:
    return {"exalted": 1.0, "mool_trikona": 0.95, "own_sign": 0.9,
            "neutral": 0.5, "debilitated": 0.1}.get(primary or "neutral", 0.5)


class _Career:
    def __init__(self, *, d1, d10, sav, shadbala, tree, now):
        self.ctx = _Ctx(d1=d1, shadbala=shadbala, vimsopaka=None, avastha=None)
        self.d1, self.d10, self.sav = d1, d10, sav
        self.now = now
        self.active = self._active(tree, now)

    # -- inputs ------------------------------------------------------

    @staticmethod
    def _active(tree: DashaTreeResponse, now: datetime) -> dict[str, str]:
        for md in tree.mahadashas:
            if not (_aware(md.start_date) <= now < _aware(md.end_date)):
                continue
            for ad in md.antardashas:
                if _aware(ad.start_date) <= now < _aware(ad.end_date):
                    return {"maha": md.lord.upper(), "antar": ad.lord.upper()}
            return {"maha": md.lord.upper(), "antar": md.lord.upper()}
        return {"maha": "", "antar": ""}

    def sav_for(self, house: int) -> tuple[int, str]:
        h = self.ctx.houses[house]
        return int(self.sav.bindus[h.sign_index]), h.sign_name

    # -- strengths ---------------------------------------------------

    def planet_strength(self, planet: str) -> tuple[float, str]:
        p = self.ctx.planets.get(planet)
        if p is None:
            return 0.5, f"{_t(planet)} unavailable"
        dig = _dignity_score(p.dignity.primary)
        entry = _shadbala_entry(self.ctx, planet)
        if entry and entry.get("ratio") is not None:
            ratio = entry["ratio"]
            val = 0.6 * min(ratio / 1.5, 1.0) + 0.4 * dig
            txt = f"{_t(planet)} Shadbala {ratio:.2f}x ({entry['label'].lower()}), {p.dignity.primary.replace('_', ' ')}"
            return val, txt
        # Rahu / Ketu: no Shadbala; use house placement
        upachaya = 0.8 if p.house_number in (3, 6, 10, 11) else 0.4
        return upachaya, f"{_t(planet)} sits in the {_ord(p.house_number)} house ({'a growth house' if upachaya > 0.5 else 'a neutral house'})"

    def house_strength(self, house: int) -> tuple[float, str]:
        h = self.ctx.houses[house]
        bindus, sign = self.sav_for(house)
        sav_n = max(0.0, min(bindus / SAV_MAX_REF, 1.0))
        lord = h.house_lord.upper()
        lp = self.ctx.planets.get(lord)
        lord_dig = _dignity_score(lp.dignity.primary) if lp else 0.5
        lh = lp.house_number if lp else 0
        place = 0.9 if lh in GOOD_HOUSES else 0.2 if lh in DUSTHANA else 0.5
        val = 0.5 * sav_n + 0.3 * lord_dig + 0.2 * place
        occ = [o for o in h.planets]
        txt = (
            f"{_ord(house)} house ({sign}, {bindus} bindus): lord {_t(lord)} "
            f"in the {_ord(lh)}, {lp.dignity.primary.replace('_', ' ') if lp else 'n/a'}"
            + (f"; occupied by {', '.join(_t(o) for o in occ)}" if occ else "")
        )
        return val, txt

    # -- D10 ---------------------------------------------------------

    def d10_info(self) -> dict[str, Any]:
        if self.d10 is None:
            return {"available": False}
        asc = self.d10.ascendant_sign_index
        houses = {}
        for sign, planets in self.d10.sign_planets.items():
            houses[(int(sign) - asc) % 12 + 1] = [p.upper() for p in planets]
        tenth_sign = (asc + 9) % 12
        lord = SIGN_LORDS[tenth_sign].upper()
        lord_sign = next(
            (pl.divisional_sign_index for k, pl in self.d10.placements.items()
             if k.upper() == lord), None)
        lord_house = None if lord_sign is None else (lord_sign - asc) % 12 + 1
        return {
            "available": True,
            "tenth_sign": SIGN_NAMES[tenth_sign],
            "tenth_occupants": houses.get(10, []),
            "tenth_lord": lord,
            "tenth_lord_house": lord_house,
            "houses": houses,
        }

    def d10_bonus(self, info: dict) -> dict[str, float]:
        out = {p: 0.0 for p in PATHS}
        if not info.get("available"):
            return out
        for h, planets in info["houses"].items():
            if h not in (3, 6, 7, 10, 11):
                continue
            for pl in planets:
                for path in PATHS:
                    if pl in PATH_NATURAL[path] and h in PATH_HOUSES[path]:
                        out[path] += 0.04
        lord, lh = info["tenth_lord"], info["tenth_lord_house"]
        if lh in (1, 4, 7, 10, 5, 9, 11, 3):
            for path in PATHS:
                if lord in PATH_NATURAL[path]:
                    out[path] += 0.03
        return {k: min(v, D10_BONUS_MAX) for k, v in out.items()}

    # -- dasha -------------------------------------------------------

    def lord_fit(self, lord: str, path: str) -> float:
        if not lord:
            return 0.0
        houses = set(PATH_HOUSES[path])
        owns = set(self.ctx.owned.get(lord, []))
        p = self.ctx.planets.get(lord)
        sits = p.house_number if p else None
        score = 0.4 * (1 if owns & houses else 0) + 0.3 * (1 if sits in houses else 0)
        score += 0.3 * (1 if lord in PATH_NATURAL[path] else 0)
        return min(score, 1.0)

    def dasha_fit(self, path: str) -> float:
        return 0.6 * self.lord_fit(self.active["maha"], path) + 0.4 * self.lord_fit(self.active["antar"], path)

    def dasha_outlook(self) -> dict[str, Any]:
        flags: list[dict[str, str]] = []
        for level, lord in (("Mahadasha", self.active["maha"]), ("Antardasha", self.active["antar"])):
            if not lord:
                continue
            p = self.ctx.planets.get(lord)
            owns = set(self.ctx.owned.get(lord, []))
            sits = p.house_number if p else None
            touch = owns | ({sits} if sits else set())
            if lord in ("RAHU", "KETU") or touch & {8, 12}:
                flags.append({"level": level, "lord": lord, "flag": "switch",
                              "text": f"{_t(lord)} {level.lower()} touches change-houses ({', '.join(_ord(h) for h in sorted(touch & {8, 12})) or 'node'}): a period that often brings career changes or restarts."})
            if touch & {6, 10} and lord not in ("RAHU", "KETU"):
                flags.append({"level": level, "lord": lord, "flag": "stability",
                              "text": f"{_t(lord)} {level.lower()} connects to the {'/'.join(_ord(h) for h in sorted(touch & {6, 10}))} house: supports steady work and advancement in an established role."})
            if touch & {3, 7, 11}:
                flags.append({"level": level, "lord": lord, "flag": "venture",
                              "text": f"{_t(lord)} {level.lower()} connects to the {'/'.join(_ord(h) for h in sorted(touch & {3, 7, 11}))} house: favours starting something of your own, networking and gains."})
        kinds = [f["flag"] for f in flags]
        if not flags:
            summary = "The running periods are neutral for career direction; results depend more on the natal strengths below."
        else:
            summary = {
                "switch": "A change-oriented phase: good for a deliberate switch, but plan it rather than react.",
                "venture": "A venture-friendly phase: a good window to start or grow something of your own.",
                "stability": "A stability phase: consolidate and grow where you are.",
            }[max(set(kinds), key=lambda k: (kinds.count(k), k == "venture"))]
        return {"mahadasha": self.active["maha"], "antardasha": self.active["antar"],
                "flags": flags, "summary": summary}


def _round(x: float, n: int = 1) -> float:
    return round(x, n)


def build_career_alignment(
    *,
    profile_id: str,
    d1: D1ChartResponse,
    d10: DivisionalChartResponse | None,
    sav: SarvashtakavargaResponse,
    shadbala: ShadbalaResponse | None,
    dasha_tree: DashaTreeResponse,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = _aware(now or datetime.now(timezone.utc))
    c = _Career(d1=d1, d10=d10, sav=sav, shadbala=shadbala, tree=dasha_tree, now=now)

    hs = {n: c.house_strength(n) for n in (3, 6, 7, 10, 11)}
    pl = {p: c.planet_strength(p) for p in ("SATURN", "SUN", "MERCURY", "VENUS", "RAHU")}
    d10i = c.d10_info()
    bonus = c.d10_bonus(d10i)
    fit = {p: c.dasha_fit(p) for p in PATHS}

    def avg(a: str, b: str) -> float:
        return (pl[a][0] + pl[b][0]) / 2

    raw = {
        "job": WEIGHTS["job"]["h6"] * hs[6][0] + WEIGHTS["job"]["saturn"] * pl["SATURN"][0]
        + WEIGHTS["job"]["sun"] * pl["SUN"][0] + WEIGHTS["job"]["h10"] * hs[10][0]
        + WEIGHTS["job"]["dasha"] * fit["job"],
        "business": WEIGHTS["business"]["h7"] * hs[7][0] + WEIGHTS["business"]["merc_ven"] * avg("MERCURY", "VENUS")
        + WEIGHTS["business"]["h10"] * hs[10][0] + WEIGHTS["business"]["h11"] * hs[11][0]
        + WEIGHTS["business"]["dasha"] * fit["business"],
        "freelance": WEIGHTS["freelance"]["h3"] * hs[3][0] + WEIGHTS["freelance"]["h10"] * hs[10][0]
        + WEIGHTS["freelance"]["h11"] * hs[11][0] + WEIGHTS["freelance"]["rahu_merc"] * avg("RAHU", "MERCURY")
        + WEIGHTS["freelance"]["dasha"] * fit["freelance"],
    }
    strength = {k: min(100.0, (v + bonus[k]) * 100) for k, v in raw.items()}
    import math
    exps = {k: math.exp((v - max(strength.values())) / SOFTMAX_T) for k, v in strength.items()}
    total = sum(exps.values())
    shares = {k: v / total * 100 for k, v in exps.items()}
    # make shares add up to exactly 100.0 after rounding
    rounded = {k: _round(v) for k, v in shares.items()}
    top_key = max(rounded, key=rounded.get)
    rounded[top_key] = _round(rounded[top_key] + (100.0 - sum(rounded.values())))

    order = sorted(PATHS, key=lambda k: (-rounded[k], PATHS.index(k)))
    primary, second = order[0], order[1]
    hybrid = rounded[primary] - rounded[second] < SPREAD_HYBRID
    label = LABELS[primary] + (f" (close to {LABELS[second].split(' /')[0].lower()})" if hybrid else "")

    sav_rows = []
    for n in (6, 7, 10, 11):
        b, sign = c.sav_for(n)
        verdict = "strong" if b >= SAV_GOOD + 2 else "supportive" if b >= SAV_GOOD else "below average"
        sav_rows.append({"house": n, "sign": sign, "bindus": b, "verdict": verdict})

    reasons = {
        "job": [hs[6][1], pl["SATURN"][1], pl["SUN"][1], hs[10][1]],
        "business": [hs[7][1], pl["MERCURY"][1], pl["VENUS"][1], hs[11][1], hs[10][1]],
        "freelance": [hs[3][1], hs[10][1], hs[11][1], pl["RAHU"][1], pl["MERCURY"][1]],
    }
    dash = c.dasha_outlook()
    for path in PATHS:
        reasons[path].append(
            f"Running {_t(c.active['maha'])}/{_t(c.active['antar'])} dasha fit for this path: {fit[path] * 100:.0f}%"
        )
        if bonus[path] > 0:
            reasons[path].append(f"D10 (Dashamsha) adds +{bonus[path] * 100:.0f} points: matching planets in key D10 houses")

    # 10th house block
    h10 = c.ctx.houses[10]
    lord10 = h10.house_lord.upper()
    lp = c.ctx.planets.get(lord10)
    tenth = {
        "sign": h10.sign_name, "occupants": [o.upper() for o in h10.planets],
        "lord": lord10, "lord_house": lp.house_number if lp else None,
        "lord_sign": lp.sign_name if lp else None,
        "lord_dignity": lp.dignity.primary if lp else None,
        "sav_bindus": c.sav_for(10)[0],
    }
    dashamsha = {
        "available": d10i.get("available", False),
        "tenth_sign": d10i.get("tenth_sign"), "tenth_occupants": d10i.get("tenth_occupants", []),
        "tenth_lord": d10i.get("tenth_lord"), "tenth_lord_house": d10i.get("tenth_lord_house"),
    }

    # domains
    weights: dict[str, float] = {}
    why: dict[str, str] = {}
    def add(planet: str | None, w: float, because: str) -> None:
        if not planet or planet not in DOMAINS:
            return
        for i, dom in enumerate(DOMAINS[planet]):
            weights[dom] = weights.get(dom, 0) + w * (1 - 0.15 * i)
            why.setdefault(dom, because)
    add(lord10, 3, f"10th lord {_t(lord10)}")
    for o in tenth["occupants"]:
        add(o, 2, f"{_t(o)} in the 10th house")
    add(d10i.get("tenth_lord"), 2, f"D10 10th lord {_t(d10i['tenth_lord'])}" if d10i.get("tenth_lord") else "")
    for o in d10i.get("tenth_occupants", []):
        add(o, 1, f"{_t(o)} in the D10 10th house")
    ranked = sorted(
        ((p, pl_[0]) for p, pl_ in ((p, c.planet_strength(p)) for p in D.PLANETS if p not in ("RAHU", "KETU"))),
        key=lambda x: -x[1],
    )
    if ranked:
        add(ranked[0][0], 1, f"strongest planet {_t(ranked[0][0])}")
    top = sorted(weights.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    mx = top[0][1] if top else 1
    domains = [{"domain": d, "weight": _round(w / mx * 100, 0), "because": why[d]} for d, w in top]

    balanced = max(rounded.values()) - min(rounded.values()) < SPREAD_BALANCED
    summary = (
        "Your chart supports all three paths about equally, so choose by temperament and current opportunity rather than by the chart alone. "
        if balanced else ""
    ) + (
        f"{'Slight edge' if balanced else 'Your chart leans'} {'to' if balanced else 'towards'} {LABELS[primary].lower()} ({rounded[primary]:.0f}%), "
        f"followed by {LABELS[second].lower()} ({rounded[second]:.0f}%)."
        + (" The top two are close, so a blend (for example a job with a side venture) may suit you." if hybrid and not balanced else "")
        + f" {dash['summary']}"
    )
    context = {
        "type": "career_alignment", "scores": rounded, "primary": primary,
        "tenth": tenth, "dashamsha": dashamsha,
        "sav": {r["house"]: r["bindus"] for r in sav_rows},
        "dasha": {"maha": dash["mahadasha"], "antar": dash["antardasha"], "flags": [f["flag"] for f in dash["flags"]]},
        "domains": [d["domain"] for d in domains[:3]],
    }
    return {
        "engine_version": ENGINE_VERSION,
        "profile_id": profile_id,
        "generated_at": now.isoformat(),
        "scores": {"job_score": rounded["job"], "business_score": rounded["business"], "freelance_score": rounded["freelance"]},
        "strength": {k: _round(v) for k, v in strength.items()},
        "primary_recommendation": primary,
        "primary_label": label,
        "secondary": second if hybrid else None,
        "balanced": balanced,
        "summary": summary,
        "reasons": reasons,
        "sav": sav_rows,
        "tenth_house": tenth,
        "dashamsha": dashamsha,
        "domains": domains,
        "dasha": dash,
        "disclaimer": DISCLAIMER,
        "ask_ai": {"question": "Explain my career alignment (job vs business vs freelance) in detail.", "context": context},
    }
