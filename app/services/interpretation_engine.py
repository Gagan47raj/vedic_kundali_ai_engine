"""Deterministic interpretation engine.

Turns an already-calculated kundali (D1, Dasha tree, Shadbala, Vimsopaka,
Avastha) into plain-language readings. Pure functions: no database, no
LLM, no I/O. The same input always gives the same output, so the result
can be cached in MongoDB and served instantly.

Five modules are produced:
  1. timeline   - Mahadasha -> Antardasha -> Pratyantardasha (active only)
  2. houses     - all 12 houses
  3. planets    - dignity / combustion / retrograde / avastha report card
  4. shadbala   - six-fold strength with strength ratio
  5. vimsopaka  - 20-point divisional support
plus a glossary of terms.

Wording is deliberately soft ("tends to", "traditionally"): these are
traditional indications, not predictions.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.domain.ephemeris.types import Graha
from app.domain.veda.dignity import DEBILITATION, EXALTATION
from app.domain.veda.sign import SIGN_LORDS
from app.schemas.avastha import AvasthaResponse
from app.schemas.chart import D1ChartResponse
from app.schemas.dasha import DashaTreeResponse
from app.schemas.shadbala import ShadbalaResponse
from app.schemas.vimsopaka_bala import VimsopakaBalaResponse
from app.services import interpretation_data as D

_EXALT_SIGN = {g.name: v[0] for g, v in EXALTATION.items()}
_DEBIL_SIGN = {g.name: v[0] for g, v in DEBILITATION.items()}
_CLASSICAL_SEVEN = tuple(p for p in D.PLANETS if p not in ("RAHU", "KETU"))


def _t(planet: str) -> str:
    return planet.title()


def _poss(planet: str) -> str:
    """Possessive: Mars' / Jupiter's."""
    name = planet.title()
    return name + ("'" if name.endswith("s") else "'s")


def _join(items: list[str]) -> str:
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Context: everything the sub-builders need, derived once
# ---------------------------------------------------------------------------

class _Ctx:
    def __init__(
        self,
        *,
        d1: D1ChartResponse,
        shadbala: ShadbalaResponse | None,
        vimsopaka: VimsopakaBalaResponse | None,
        avastha: AvasthaResponse | None,
    ) -> None:
        self.d1 = d1
        self.planets = {k.upper(): v for k, v in d1.planets.items()}
        self.houses = {int(k): v for k, v in d1.houses.items()}
        self.asc_sign = d1.ascendant.sign_index
        self.avastha = (
            {k.upper(): v for k, v in avastha.planets.items()} if avastha else {}
        )
        self.vimsopaka = (
            {k.upper(): v for k, v in vimsopaka.planets.items()}
            if vimsopaka else {}
        )
        self.shadbala_method = shadbala.method_version if shadbala else None
        self.shadbala = (
            {k.upper(): v for k, v in shadbala.planets.items()}
            if shadbala else {}
        )
        # house lord -> [house numbers]
        self.owned: dict[str, list[int]] = {}
        for n, h in sorted(self.houses.items()):
            self.owned.setdefault(h.house_lord.upper(), []).append(n)
        # planet -> houses it aspects
        self.aspected_houses: dict[str, set[int]] = {}
        for a in d1.aspects:
            self.aspected_houses.setdefault(
                a.aspecting_planet.upper(), set()
            ).add(a.aspected_house)

    # -- lookups ------------------------------------------------------

    def house_of(self, planet: str) -> int | None:
        p = self.planets.get(planet)
        return p.house_number if p else None

    def influences(self, planet: str, houses: set[int]) -> list[str]:
        """Why `planet` touches any of `houses` (owns / sits / aspects)."""
        why: list[str] = []
        owned = [h for h in self.owned.get(planet, []) if h in houses]
        if owned:
            why.append("owns the " + _join([D.ordinal(h) for h in owned]))
        sits = self.house_of(planet)
        if sits in houses:
            why.append(f"sits in the {D.ordinal(sits)}")
        aspected = sorted(self.aspected_houses.get(planet, set()) & houses)
        if aspected:
            why.append("aspects the " + _join([D.ordinal(h) for h in aspected]))
        return why


# ---------------------------------------------------------------------------
# Strength helpers shared by several modules
# ---------------------------------------------------------------------------

def _shadbala_required(ctx: _Ctx, planet: str) -> float | None:
    classical = D.SHADBALA_MIN_CLASSICAL.get(planet)
    if classical is None:
        return None
    if ctx.shadbala_method in D.SIMPLIFIED_METHODS:
        mean = sum(D.SHADBALA_MIN_CLASSICAL.values()) / len(
            D.SHADBALA_MIN_CLASSICAL
        )
        factor = (D.SIMPLIFIED_MAX_TOTAL / 2.0) / mean
        return round(classical * factor, 2)
    return classical


def _band(ratio: float) -> tuple[str, str]:
    for upper, code, label in D.SHADBALA_BANDS:
        if ratio < upper:
            return code, label
    return D.SHADBALA_BANDS[-1][1], D.SHADBALA_BANDS[-1][2]


def _shadbala_entry(ctx: _Ctx, planet: str) -> dict | None:
    sb = ctx.shadbala.get(planet)
    if sb is None:
        return None
    required = _shadbala_required(ctx, planet)
    entry: dict[str, Any] = {
        "planet": planet,
        "components": {
            "sthana_bala": round(sb.sthana_bala, 2),
            "dig_bala": round(sb.dig_bala, 2),
            "kala_bala": round(sb.kala_bala, 2),
            "cheshta_bala": round(sb.cheshta_bala, 2),
            "naisargika_bala": round(sb.naisargika_bala, 2),
            "drik_bala": round(sb.drik_bala, 2),
        },
        "total_rupas": round(sb.total_rupas, 2),
        "required_min": required,
        "ratio": None,
        "band": None,
        "label": None,
    }
    if required:
        ratio = round(sb.total_rupas / required, 2)
        code, label = _band(ratio)
        entry.update(ratio=ratio, band=code, label=label)
    return entry


def _vimsopaka_entry(ctx: _Ctx, planet: str) -> dict | None:
    v = ctx.vimsopaka.get(planet)
    if v is None:
        return None
    total = round(v.total_score, 2)
    supportive = total >= D.VIMSOPAKA_THRESHOLD
    return {
        "planet": planet,
        "total_score": total,
        "max_score": 20,
        "scores": {
            "d1": round(v.d1_score, 2), "d2": round(v.d2_score, 2),
            "d3": round(v.d3_score, 2), "d9": round(v.d9_score, 2),
            "d12": round(v.d12_score, 2), "d30": round(v.d30_score, 2),
        },
        "supportive": supportive,
        "label": (
            "Generally supportive during its Dasha"
            if supportive
            else "Results may require extra conscious effort in its Dasha"
        ),
    }


_DIGNITY_PHRASE = {
    "exalted": "exalted",
    "mool_trikona": "in its Mool Trikona",
    "own_sign": "in its own sign",
    "friendly": "in a friend's sign",
    "neutral": "in a neutral sign",
    "enemy": "in an enemy's sign",
    "debilitated": "debilitated",
}


def _neecha_bhanga(ctx: _Ctx, planet: str) -> dict:
    """Classical cancellation-of-debilitation check (two common rules)."""
    p = ctx.planets.get(planet)
    if p is None or not p.dignity.is_debilitated or planet not in _EXALT_SIGN:
        return {"applies": False, "reasons": []}
    if planet in ("RAHU", "KETU"):
        return {"applies": False, "reasons": []}

    moon = ctx.planets.get("MOON")
    refs = [("Lagna", ctx.asc_sign)]
    if moon is not None:
        refs.append(("Moon", moon.sign_index))

    def in_kendra(sign_index: int, ref: int) -> bool:
        return (((sign_index - ref) % 12) + 1) in D.KENDRA

    candidates = [
        (SIGN_LORDS[_DEBIL_SIGN[planet]].upper(),
         "the lord of its sign of debilitation"),
        (SIGN_LORDS[_EXALT_SIGN[planet]].upper(),
         "the lord of its sign of exaltation"),
    ]
    reasons: list[str] = []
    for who, role in candidates:
        q = ctx.planets.get(who)
        if q is None:
            continue
        for ref_name, ref_sign in refs:
            if in_kendra(q.sign_index, ref_sign):
                reasons.append(
                    f"{_t(who)}, {role}, is in a kendra from the {ref_name}"
                )
    return {"applies": bool(reasons), "reasons": reasons}


def _strength_sentence(ctx: _Ctx, planet: str) -> str:
    p = ctx.planets.get(planet)
    if p is None:
        return ""
    bits = [f"{_t(planet)} is {_DIGNITY_PHRASE.get(p.dignity.primary, 'placed')}"]
    if p.is_retrograde:
        bits[0] += " and retrograde"
    s = bits[0]
    if p.combustion.is_combust:
        s += ", and combust (close to the Sun)"
    parts = [s]
    sb = _shadbala_entry(ctx, planet)
    if sb and sb["label"]:
        parts.append(f"its Shadbala is {sb['label'].lower()}")
    vm = _vimsopaka_entry(ctx, planet)
    if vm:
        parts.append(f"its Vimsopaka score is {vm['total_score']:g}/20")
    return "; ".join(parts) + "."


# ---------------------------------------------------------------------------
# 1. Life timeline
# ---------------------------------------------------------------------------

def _lord_facts(ctx: _Ctx, lord: str) -> dict:
    p = ctx.planets.get(lord)
    owns = list(ctx.owned.get(lord, []))
    via: str | None = None
    agenda_houses = owns
    if not owns and p is not None:
        # Rahu / Ketu own no house: they act through their sign's lord.
        via = SIGN_LORDS[p.sign_index].upper()
        agenda_houses = list(ctx.owned.get(via, []))
    return {
        "lord": lord,
        "owns": owns,
        "acts_through": via,
        "agenda_houses": agenda_houses,
        "sits_house": p.house_number if p else None,
        "sits_sign": p.sign_name if p else None,
    }


def _agenda_text(facts: dict) -> str:
    houses = facts["agenda_houses"]
    if not houses:
        return D.PLANET_PROFILE[facts["lord"]]["agenda"]
    return ", ".join(D.HOUSE_PROFILE[h]["short"] for h in houses[:3])


def _period_summary(ctx: _Ctx, level: str, lord: str, parent: str | None,
                    grandparent: str | None) -> tuple[str, str, dict]:
    facts = _lord_facts(ctx, lord)
    facts["parent"] = parent
    name = _t(lord)
    sentences: list[str] = []

    if level != "maha" and parent:
        mp = ctx.house_of(parent)
        lp = ctx.house_of(lord)
        if mp and lp:
            rel = ((lp - mp) % 12) + 1
            facts["from_parent_house"] = rel
            if rel in D.DUSTHANA:
                tone = "a more testing combination that tends to need patience"
            else:
                tone = "a generally cooperative combination"
            sentences.append(
                f"Inside the {_t(parent)} period, {name} adds its own agenda. "
                f"{name} sits in the {D.ordinal(rel)} house from {_t(parent)}, "
                f"{tone}."
            )
        else:
            sentences.append(
                f"Inside the {_t(parent)} period, {name} adds its own agenda."
            )

    if facts["owns"]:
        owned = facts["owns"]
        themes = _join([D.HOUSE_PROFILE[h]["theme"] for h in owned])
        sentences.append(
            f"{name} rules your {_join([D.ordinal(h) for h in owned])} "
            f"house{'s' if len(owned) > 1 else ''} ({themes}), so this time "
            f"tends to centre on {_agenda_text(facts)}."
        )
    elif facts["acts_through"]:
        via = facts["acts_through"]
        vh = facts["agenda_houses"]
        sentences.append(
            f"{name} owns no house; it tends to act through {_t(via)}, "
            + (
                f"which rules the {_join([D.ordinal(h) for h in vh])} house"
                f"{'s' if len(vh) > 1 else ''} "
                f"({_agenda_text(facts)}). "
                if vh else "the lord of its sign. "
            )
            + f"Its own flavour is {D.PLANET_PROFILE[lord]['agenda']}."
        )

    if facts["sits_house"]:
        h = facts["sits_house"]
        sentences.append(
            f"It sits in your {D.ordinal(h)} house in {facts['sits_sign']} "
            f"({D.HOUSE_PROFILE[h]['theme']}), so events tend to play out "
            f"through {D.HOUSE_PROFILE[h]['short']}."
        )
    strength = _strength_sentence(ctx, lord)
    if strength:
        sentences.append(strength)

    level_name = {"maha": "Mahadasha", "antar": "Antardasha",
                  "pratyantar": "Pratyantardasha"}[level]
    if level == "maha":
        headline = f"{name} Mahadasha: {_agenda_text(facts)}"
    elif level == "antar":
        headline = f"{_t(parent or '')} / {name}: {_agenda_text(facts)}"
    else:
        headline = f"{_t(grandparent or '')} / {_t(parent or '')} / {name}"
    _ = level_name
    return headline, " ".join(sentences), facts


def _age_tags(ctx: _Ctx, lord: str, age_from: float, age_to: float) -> list[dict]:
    tags: list[dict] = []
    for rule in D.AGE_RULES:
        w0, w1 = rule["ages"]
        if age_to < w0 or age_from > w1:
            continue
        reasons: list[str] = []
        lord_of = rule.get("lord_of", set())
        owned = [h for h in ctx.owned.get(lord, []) if h in lord_of]
        if owned:
            reasons.append(
                f"{_t(lord)} rules the {_join([D.ordinal(h) for h in owned])} house"
            )
        if lord in rule.get("planets", set()):
            houses = rule.get("houses", set())
            if houses:
                why = ctx.influences(lord, houses)
                if why:
                    reasons.append(f"{_t(lord)} " + _join(why))
            else:
                reasons.append(f"{_t(lord)} is one of the activating planets")
        if reasons:
            tags.append({
                "tag": rule["tag"],
                "label": rule["label"],
                "text": rule["text"],
                "reasons": reasons,
                "age_window": [w0, w1],
            })
    return tags


def _phase(start: datetime, end: datetime, now: datetime) -> str:
    if end <= now:
        return "past"
    if start > now:
        return "future"
    return "present"


def build_timeline(ctx: _Ctx, tree: DashaTreeResponse, birth: datetime,
                   now: datetime) -> list[dict]:
    birth = _aware(birth)

    def age(dt: datetime) -> float:
        return max(0.0, (_aware(dt) - birth).days / 365.25)

    def base(level, pid, lord, start, end, years, is_balance, parent, grand):
        start, end = _aware(start), _aware(end)
        headline, summary, facts = _period_summary(
            ctx, level, lord, parent, grand
        )
        return {
            "period_id": pid,
            "level": level,
            "lord": lord,
            "start": _iso(start),
            "end": _iso(end),
            "duration_years": round(years, 2),
            "is_balance": is_balance,
            "age_from": round(age(start), 1),
            "age_to": round(age(end), 1),
            "phase": _phase(start, end, now),
            "headline": headline,
            "summary": summary,
            "facts": facts,
            "tags": [],
            "verified_by_user": None,
            "user_note": None,
            "children": [],
        }

    out: list[dict] = []
    for mi, md in enumerate(tree.mahadashas):
        m = base("maha", f"MD{mi}", md.lord.upper(), md.start_date,
                 md.end_date, md.duration_years, md.is_balance, None, None)
        for ai, ad in enumerate(md.antardashas):
            a = base("antar", f"MD{mi}-AD{ai}", ad.lord.upper(),
                     ad.start_date, ad.end_date, ad.duration_years,
                     ad.is_balance, md.lord.upper(), None)
            if a["phase"] in ("past", "present"):
                a["tags"] = _age_tags(ctx, a["lord"], a["age_from"], a["age_to"])
            if a["phase"] == "present":
                for pi, pd in enumerate(ad.pratyantardashas):
                    pdd = base(
                        "pratyantar", f"MD{mi}-AD{ai}-PD{pi}", pd.lord.upper(),
                        pd.start_date, pd.end_date, pd.duration_years, False,
                        ad.lord.upper(), md.lord.upper(),
                    )
                    a["children"].append(pdd)
            m["children"].append(a)
        seen: dict[str, dict] = {}
        for a in m["children"]:
            for tg in a["tags"]:
                seen.setdefault(tg["tag"], {"tag": tg["tag"], "label": tg["label"]})
        m["tags"] = list(seen.values())
        out.append(m)
    return out


# ---------------------------------------------------------------------------
# 2. Houses
# ---------------------------------------------------------------------------

def _lord_placement_text(house: int, lord: str, lord_house: int) -> str:
    theme_a = D.HOUSE_PROFILE[house]["short"]
    theme_b = D.HOUSE_PROFILE[lord_house]["short"]
    if lord_house == house:
        flavour = D.LORD_PLACEMENT_FLAVOUR["own"]
    elif lord_house in D.TRIKONA:
        flavour = D.LORD_PLACEMENT_FLAVOUR["trikona"]
    elif lord_house in D.KENDRA:
        flavour = D.LORD_PLACEMENT_FLAVOUR["kendra"]
    elif lord_house in D.DUSTHANA:
        flavour = D.LORD_PLACEMENT_FLAVOUR["dusthana"]
    elif lord_house in (2, 11):
        flavour = D.LORD_PLACEMENT_FLAVOUR["wealth"]
    else:
        flavour = D.LORD_PLACEMENT_FLAVOUR["effort"]
    return (
        f"The lord of the {D.ordinal(house)} ({_t(lord)}) {flavour}. "
        f"Matters of {theme_a} tend to be channelled through {theme_b}."
    )


def _occupant_text(ctx: _Ctx, planet: str, house: int) -> str:
    prof = D.PLANET_PROFILE[planet]
    p = ctx.planets[planet]
    base = (
        f"{_t(planet)} ({prof['keywords']}) in the {D.ordinal(house)} house "
        f"brings its themes into {D.HOUSE_PROFILE[house]['short']}."
    )
    note = D.PLANET_IN_HOUSE_NOTES.get((planet, house))
    extra = []
    if p.dignity.primary in ("exalted", "own_sign", "mool_trikona"):
        extra.append(f"It is {_DIGNITY_PHRASE[p.dignity.primary]}, which tends to strengthen these results.")
    elif p.dignity.primary == "debilitated":
        extra.append("It is debilitated here, so these matters tend to ask for extra effort.")
    return " ".join([base] + ([note] if note else []) + extra)


def _house_status(ctx: _Ctx, n: int) -> tuple[str, list[str], int]:
    h = ctx.houses[n]
    lord = h.house_lord.upper()
    lp = ctx.planets.get(lord)
    score = 0
    reasons: list[str] = []

    if lp is not None:
        lh = lp.house_number
        if lh in D.KENDRA or lh in D.TRIKONA:
            score += 2
            reasons.append(f"Lord {_t(lord)} is well placed in the {D.ordinal(lh)} house")
        elif lh in D.DUSTHANA and n not in D.DUSTHANA:
            score -= 2
            reasons.append(f"Lord {_t(lord)} is in the {D.ordinal(lh)} (a house of challenge)")
        if lp.dignity.primary in ("exalted", "own_sign", "mool_trikona"):
            score += 1
            reasons.append(f"Lord {_t(lord)} is {_DIGNITY_PHRASE[lp.dignity.primary]}")
        elif lp.dignity.is_debilitated:
            nb = _neecha_bhanga(ctx, lord)
            score += 0 if nb["applies"] else -1
            reasons.append(
                f"Lord {_t(lord)} is debilitated"
                + (" (cancelled by Neecha Bhanga)" if nb["applies"] else "")
            )

    for occ in h.planets:
        occ = occ.upper()
        nature = D.PLANET_PROFILE.get(occ, {}).get("nature")
        if nature == "benefic":
            score += 1
            reasons.append(f"Benefic {_t(occ)} sits here")
        elif nature == "malefic":
            if n in D.UPACHAYA:
                score += 1
                reasons.append(f"{_t(occ)} does well in this growth house")
            else:
                score -= 1
                reasons.append(f"Malefic {_t(occ)} sits here")

    for asp in D.KEY_ASPECTORS:
        if n in ctx.aspected_houses.get(asp, set()):
            if asp == "JUPITER":
                score += 1
                reasons.append("Receives Jupiter's supportive aspect")
            elif n not in D.UPACHAYA:
                score -= 1
                reasons.append(f"Receives {_poss(asp)} demanding aspect")

    status = "Strong" if score >= 2 else "Challenged" if score <= -1 else "Average"
    return status, reasons, score


def build_houses(ctx: _Ctx) -> list[dict]:
    out: list[dict] = []
    for n in range(1, 13):
        h = ctx.houses[n]
        lord = h.house_lord.upper()
        lp = ctx.planets.get(lord)
        status, reasons, score = _house_status(ctx, n)
        occupants = [
            {"planet": o.upper(), "text": _occupant_text(ctx, o.upper(), n)}
            for o in h.planets if o.upper() in ctx.planets
        ]
        aspects = []
        for a in ctx.d1.aspects:
            asp = a.aspecting_planet.upper()
            if a.aspected_house == n and asp in D.KEY_ASPECTORS:
                aspects.append({
                    "planet": asp,
                    "type": a.aspect_type,
                    "tone": D.ASPECT_TEXT[asp]["tone"],
                    "text": D.ASPECT_TEXT[asp]["text"],
                })
        lord_block = None
        if lp is not None:
            lord_block = {
                "planet": lord,
                "sits_house": lp.house_number,
                "sits_sign": lp.sign_name,
                "text": _lord_placement_text(n, lord, lp.house_number),
            }
        prof = D.HOUSE_PROFILE[n]
        summary = f"{prof['theme']}: {prof['keywords']}."
        if lord_block:
            summary += " " + lord_block["text"]
        card = {
            "house": n,
            "sign": h.sign_name,
            "theme": prof["theme"],
            "keywords": prof["keywords"],
            "lord": lord_block,
            "occupants": occupants,
            "aspects": aspects,
            "status": status,
            "status_reasons": reasons,
            "summary": summary,
        }
        card["ask_ai"] = {
            "question": f"Explain my {D.ordinal(n)} house ({prof['short']}) in detail.",
            "context": {
                "type": "house", "house": n, "sign": h.sign_name,
                "theme": prof["theme"], "status": status,
                "lord": ({"planet": lord, "house": lp.house_number,
                          "sign": lp.sign_name} if lp else None),
                "occupants": [o["planet"] for o in occupants],
                "aspects": [a["planet"] for a in aspects],
            },
        }
        out.append(card)
    return out


# ---------------------------------------------------------------------------
# 3. Planet report card
# ---------------------------------------------------------------------------

def build_planets(ctx: _Ctx) -> list[dict]:
    out: list[dict] = []
    for planet in D.PLANETS:
        p = ctx.planets.get(planet)
        if p is None:
            continue
        flags = [s for s in p.dignity.states] or ["neutral"]
        nb = _neecha_bhanga(ctx, planet)
        av = ctx.avastha.get(planet)
        avastha_block = None
        if av is not None:
            b, dpt = av.baladi.avastha, av.deepthadi.avastha
            avastha_block = {
                "baladi": b,
                "baladi_text": D.BALADI_TEXT.get(b, {}).get("text", ""),
                "deepthadi": dpt,
                "deepthadi_text": D.DEEPTHADI_TEXT.get(dpt, ""),
            }
        combust = {
            "is_combust": p.combustion.is_combust,
            "separation_deg": round(p.combustion.separation, 2),
            "limit_deg": round(p.combustion.orb, 2),
            "text": (
                f"{p.combustion.separation:.1f}° from the Sun "
                f"(combustion limit {p.combustion.orb:.0f}°)"
                if p.combustion.is_combust else None
            ),
        }
        dignity_text = {
            "exalted": "Exalted: strongest placement, results tend to come easily.",
            "mool_trikona": "In Mool Trikona: very effective placement.",
            "own_sign": "In its own sign: comfortable and reliable.",
            "friendly": "In a friend's sign: supported.",
            "neutral": "In a neutral sign: steady, moderate results.",
            "enemy": "In an enemy's sign: results come with some friction.",
            "debilitated": (
                "Debilitated: the matters it governs ask for extra effort and bring "
                "lessons, often turned into hard-won skill."
                + (" Neecha Bhanga applies, which tends to soften this." if nb["applies"] else "")
            ),
        }.get(p.dignity.primary, "")
        summary = (
            f"{_t(planet)} is in {p.sign_name} in the {D.ordinal(p.house_number)} house "
            f"({D.HOUSE_PROFILE[p.house_number]['short']}). {dignity_text}"
        )
        if p.is_retrograde:
            summary += " It is retrograde, so its energy tends to turn inward and results can be delayed or revisited."
        if p.combustion.is_combust:
            summary += " It is combust, so it can feel overshadowed by the Sun."
        card = {
            "planet": planet,
            "sign": p.sign_name,
            "house": p.house_number,
            "degree": round(p.degree_in_sign, 2),
            "nakshatra": p.nakshatra_name,
            "pada": p.pada,
            "dignity": {
                "primary": p.dignity.primary,
                "flags": flags,
                "text": dignity_text,
                "neecha_bhanga": nb,
            },
            "combust": combust,
            "retrograde": p.is_retrograde,
            "avastha": avastha_block,
            "keywords": D.PLANET_PROFILE[planet]["keywords"],
            "summary": summary,
            "ask_ai": {
                "question": f"What does {_t(planet)} in my chart mean for me?",
                "context": {
                    "type": "planet", "planet": planet, "sign": p.sign_name,
                    "house": p.house_number, "dignity": p.dignity.primary,
                    "retrograde": p.is_retrograde,
                    "combust": p.combustion.is_combust,
                    "avastha": (avastha_block or {}).get("baladi"),
                },
            },
        }
        out.append(card)
    return out


# ---------------------------------------------------------------------------
# 4. Shadbala
# ---------------------------------------------------------------------------

def build_shadbala(ctx: _Ctx) -> dict | None:
    if not ctx.shadbala:
        return None
    entries = [e for pl in _CLASSICAL_SEVEN if (e := _shadbala_entry(ctx, pl))]
    for e in entries:
        pl = e["planet"]
        e["ask_ai"] = {
            "question": f"How strong is {_t(pl)} in my chart and what does that mean?",
            "context": {
                "type": "shadbala", "planet": pl,
                "total_rupas": e["total_rupas"], "ratio": e["ratio"],
                "band": e["label"], "components": e["components"],
            },
        }
    rated = [e for e in entries if e["ratio"] is not None]
    strongest = max(rated, key=lambda e: e["ratio"]) if rated else None
    weakest = min(rated, key=lambda e: e["ratio"]) if rated else None
    simplified = ctx.shadbala_method in D.SIMPLIFIED_METHODS
    return {
        "method_version": ctx.shadbala_method,
        "scale_note": (
            "This app uses a simplified Shadbala: each component is scored 0-1 "
            "(maximum total 6.0). Classical minimums are scaled to this range, "
            "so compare planets with each other rather than with textbook rupa values."
            if simplified else
            "Classical minimum strengths in rupas."
        ),
        "component_text": D.SHADBALA_COMPONENT_TEXT,
        "bands": [
            {"code": c, "label": lbl, "below": (None if u == float("inf") else u)}
            for u, c, lbl in D.SHADBALA_BANDS
        ],
        "planets": entries,
        "strongest": (
            {"planet": strongest["planet"], "ratio": strongest["ratio"],
             "title": "Strongest planet (chart leader)",
             "text": f"{_t(strongest['planet'])} is the best supported planet in your chart; "
                     f"its themes ({D.PLANET_PROFILE[strongest['planet']]['agenda']}) tend to be reliable assets."}
            if strongest else None
        ),
        "weakest": (
            {"planet": weakest["planet"], "ratio": weakest["ratio"],
             "title": "Weakest planet (area needing focus)",
             "text": f"{_t(weakest['planet'])} has the least support; "
                     f"its themes ({D.PLANET_PROFILE[weakest['planet']]['agenda']}) tend to benefit from conscious attention."}
            if weakest else None
        ),
    }


# ---------------------------------------------------------------------------
# 5. Vimsopaka
# ---------------------------------------------------------------------------

def build_vimsopaka(ctx: _Ctx) -> dict | None:
    if not ctx.vimsopaka:
        return None
    entries = [e for pl in _CLASSICAL_SEVEN if (e := _vimsopaka_entry(ctx, pl))]
    for e in entries:
        pl = e["planet"]
        e["ask_ai"] = {
            "question": f"What does {_t(pl)}'s Vimsopaka score mean for me?",
            "context": {
                "type": "vimsopaka", "planet": pl,
                "total_score": e["total_score"], "scores": e["scores"],
                "label": e["label"],
            },
        }
    return {
        "threshold": D.VIMSOPAKA_THRESHOLD,
        "vargas": list(D.VIMSOPAKA_VARGAS),
        "contrast": (
            "Shadbala is a planet's raw strength in the main chart. "
            "Vimsopaka Bala shows how consistently it is well placed across the "
            "divisional charts (D1, D2, D3, D9, D12, D30)."
        ),
        "planets": entries,
    }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def _attach_timeline_ask_ai(items: list[dict]) -> None:
    for it in items:
        level = {"maha": "Mahadasha", "antar": "Antardasha",
                 "pratyantar": "Pratyantardasha"}[it["level"]]
        it["ask_ai"] = {
            "question": f"What does my {_t(it['lord'])} {level} mean for me?",
            "context": {
                "type": "dasha", "level": it["level"], "lord": it["lord"],
                "start": it["start"][:10], "end": it["end"][:10],
                "phase": it["phase"], "facts": it["facts"],
            },
        }
        _attach_timeline_ask_ai(it["children"])


def build_interpretation(
    *,
    profile_id: str,
    birth_datetime: datetime,
    d1: D1ChartResponse,
    dasha_tree: DashaTreeResponse | None,
    shadbala: ShadbalaResponse | None,
    vimsopaka: VimsopakaBalaResponse | None,
    avastha: AvasthaResponse | None,
    now: datetime | None = None,
) -> dict:
    """Build the full interpretation document (JSON-serialisable)."""
    now = _aware(now or datetime.now(timezone.utc))
    ctx = _Ctx(d1=d1, shadbala=shadbala, vimsopaka=vimsopaka, avastha=avastha)

    timeline = (
        build_timeline(ctx, dasha_tree, birth_datetime, now)
        if dasha_tree is not None else []
    )
    _attach_timeline_ask_ai(timeline)

    return {
        "engine_version": D.ENGINE_VERSION,
        "profile_id": profile_id,
        "generated_at": _iso(now),
        "ascendant": {
            "sign": d1.ascendant.sign_name,
            "degree": round(d1.ascendant.degree_in_sign, 2),
        },
        "glossary": D.GLOSSARY,
        "timeline": timeline,
        "houses": build_houses(ctx),
        "planets": build_planets(ctx),
        "shadbala": build_shadbala(ctx),
        "vimsopaka": build_vimsopaka(ctx),
    }


def collect_period_ids(timeline: list[dict]) -> set[str]:
    ids: set[str] = set()

    def walk(items: list[dict]) -> None:
        for it in items:
            ids.add(it["period_id"])
            walk(it["children"])

    walk(timeline)
    return ids
