"""Practical Upay (remedies): deterministic rule dictionary + helpers.

Triggers (all computed in Python, no LLM):
  - doshas detected in the chart (Grahan, Guru Chandal, Manglik, Pitra, Kaal Sarp)
  - planets whose Shadbala ratio is below 1.0
  - challenging transits: Sade Sati / Ashtama Shani (Saturn from natal Moon)
  - a running Maha/Antardasha whose lord rules the 6th, 8th or 12th house

Every remedy is practical and low-cost: a habit, a charity idea, a mantra
(optional) or a lifestyle adjustment. Nothing asks for expensive gemstones
or rituals. Helpers (`upay_for_planet`, `upay_for_dosha`, `format_upay_lines`)
are importable by the Interpretation panel and the AI chat.
"""

from __future__ import annotations

from typing import Any

from app.services import interpretation_data as D

DISCLAIMER = (
    "Upay are optional traditional practices for reflection and good habits. "
    "They are not medical, legal or financial advice and need no costly purchases."
)

CATEGORIES = ("habit", "charity", "mantra", "lifestyle")


def _r(category: str, text: str) -> dict[str, str]:
    return {"category": category, "text": text}


PLANET_UPAY: dict[str, list[dict[str, str]]] = {
    "SUN": [
        _r("habit", "Wake up around sunrise and spend 5-10 minutes in morning light."),
        _r("lifestyle", "Take ownership of one responsibility at work or home and finish it visibly."),
        _r("charity", "Offer help or wheat/jaggery to someone in need on Sundays."),
        _r("mantra", "Optional: 'Om Suryaya Namah' 11 times in the morning."),
    ],
    "MOON": [
        _r("habit", "Keep a regular sleep time and a short evening wind-down without screens."),
        _r("lifestyle", "Spend time near water or greenery and journal your feelings weekly."),
        _r("charity", "Offer milk, rice or a meal to someone on Mondays."),
        _r("mantra", "Optional: 'Om Chandraya Namah' 11 times in the evening."),
    ],
    "MARS": [
        _r("habit", "Do regular physical exercise to channel energy (walk, run, strength work)."),
        _r("lifestyle", "Pause 10 seconds before reacting in arguments; avoid risky shortcuts."),
        _r("charity", "Donate to a local fitness, fire-safety or blood-donation cause on Tuesdays."),
        _r("mantra", "Optional: 'Om Mangalaya Namah' 11 times."),
    ],
    "MERCURY": [
        _r("habit", "Read or write for 15 minutes daily and keep your schedule written down."),
        _r("lifestyle", "Double-check numbers and messages before sending; reduce multitasking."),
        _r("charity", "Donate books or stationery to students on Wednesdays."),
        _r("mantra", "Optional: 'Om Budhaya Namah' 11 times."),
    ],
    "JUPITER": [
        _r("habit", "Set aside time weekly to learn something new or mentor someone."),
        _r("lifestyle", "Respect teachers and elders; keep promises and plan finances with a long view."),
        _r("charity", "Support education or feed people on Thursdays."),
        _r("mantra", "Optional: 'Om Gurave Namah' 11 times."),
    ],
    "VENUS": [
        _r("habit", "Keep your living space clean and pleasant; schedule time for hobbies and relationships."),
        _r("lifestyle", "Practise gratitude and small acts of care toward your partner or close friends."),
        _r("charity", "Donate clothes or food to those in need on Fridays."),
        _r("mantra", "Optional: 'Om Shukraya Namah' 11 times."),
    ],
    "SATURN": [
        _r("habit", "Build a fixed routine and finish tasks on time; patience pays off with Saturn."),
        _r("lifestyle", "Treat employees, juniors and service workers fairly and kindly."),
        _r("charity", "Help the elderly or workers (food, warm clothes, tips) on Saturdays."),
        _r("mantra", "Optional: 'Om Shanaishcharaya Namah' 11 times."),
    ],
    "RAHU": [
        _r("lifestyle", "Limit doom-scrolling and impulsive decisions; verify before you trust."),
        _r("habit", "Practise 10 minutes of breathing or meditation to settle restlessness."),
        _r("charity", "Support a cleanliness or sanitation drive, or help someone who is overlooked."),
    ],
    "KETU": [
        _r("habit", "Spend quiet time daily without devices; declutter one small space weekly."),
        _r("lifestyle", "Finish what you start before moving on; avoid isolating for long stretches."),
        _r("charity", "Feed stray animals or support an animal shelter."),
    ],
}

DOSHA_UPAY: dict[str, dict[str, Any]] = {
    "grahan": {
        "label": "Grahan Dosha",
        "meaning": "A luminary (Sun or Moon) is conjunct a node, which can bring emotional or confidence swings.",
        "remedies": [
            _r("habit", "Keep a regular routine for sleep and meals to steady mood and energy."),
            _r("lifestyle", "Avoid big decisions when stressed; give yourself a 24-hour cooling-off period."),
            _r("charity", "Do a small service on Amavasya or Purnima days (food drive, helping a neighbour)."),
            _r("mantra", "Optional: 'Om Namah Shivaya' for calm."),
        ],
    },
    "guru chandal": {
        "label": "Guru Chandal Dosha",
        "meaning": "Jupiter is conjunct a node, which can blur judgement or traditional values.",
        "remedies": [
            _r("habit", "Take advice from a trusted mentor before major decisions."),
            _r("lifestyle", "Verify information and advisers; avoid get-rich-quick offers."),
            _r("charity", "Support a teacher, school or learning cause on Thursdays."),
            _r("mantra", "Optional: 'Om Gurave Namah' on Thursdays."),
        ],
    },
    "manglik": {
        "label": "Manglik Dosha",
        "meaning": "Mars sits in a sensitive house, which can add intensity or friction in close relationships.",
        "remedies": [
            _r("habit", "Exercise regularly and learn calm communication; discuss expectations openly."),
            _r("lifestyle", "In relationships, agree on how to handle disagreements before they happen."),
            _r("charity", "Donate to a blood bank or help a community kitchen on Tuesdays."),
            _r("mantra", "Optional: 'Om Angarakaya Namah' on Tuesdays."),
        ],
    },
    "pitra": {
        "label": "Pitra Dosha",
        "meaning": "Indicators linked to ancestors and the 9th house suggest honouring family obligations.",
        "remedies": [
            _r("lifestyle", "Spend time with elders and keep family traditions or records alive."),
            _r("charity", "Feed people or donate to a cause in the memory of ancestors, e.g. on Amavasya."),
            _r("habit", "Reconcile an old family disagreement if you safely can."),
        ],
    },
    "kaal sarp": {
        "label": "Kaal Sarp Dosha",
        "meaning": "All planets lie between the nodes, often described as a life of intense highs and lows.",
        "remedies": [
            _r("habit", "Break big goals into steps and track progress; consistency steadies the pattern."),
            _r("lifestyle", "Build savings and support networks to cushion the ups and downs."),
            _r("charity", "Feed birds or stray animals regularly."),
        ],
    },
}

TRANSIT_UPAY: dict[str, dict[str, Any]] = {
    "sade_sati": {
        "label": "Sade Sati (Saturn over your Moon)",
        "meaning": "Saturn is within one sign of your natal Moon: a long phase that tends to test patience and ask for discipline.",
        "remedies": [
            _r("habit", "Keep sleep, exercise and finances disciplined; avoid over-committing."),
            _r("lifestyle", "Lean on routine and close friends; do not make large irreversible decisions in a low mood."),
            _r("charity", "Regularly help elderly people or workers, especially on Saturdays."),
        ],
    },
    "ashtama_shani": {
        "label": "Ashtama Shani (Saturn 8th from Moon)",
        "meaning": "Saturn is in the 8th from your natal Moon: a phase of slow progress and caution.",
        "remedies": [
            _r("habit", "Drive and travel carefully; get routine health check-ups."),
            _r("lifestyle", "Avoid guaranteeing others' loans or risky investments for now."),
            _r("charity", "Serve at a shelter or help an elderly neighbour on Saturdays."),
        ],
    },
}

DASHA_UPAY = {
    "label": "Challenging dasha lord",
    "meaning_tpl": "{lord} rules the {houses} house, so this period tends to ask for extra effort in those areas.",
    "remedies": [
        _r("habit", "Plan conservatively, keep a buffer of time and money, and review progress monthly."),
        _r("lifestyle", "Prioritise health and relationships over short-term wins in this period."),
    ],
}

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def upay_for_planet(planet: str) -> list[dict[str, str]]:
    return [dict(x) for x in PLANET_UPAY.get(planet.upper(), [])]


def upay_for_dosha(name: str) -> dict[str, Any] | None:
    low = name.lower()
    for key, val in DOSHA_UPAY.items():
        if key in low:
            return {"label": val["label"], "meaning": val["meaning"],
                    "remedies": [dict(x) for x in val["remedies"]]}
    return None


def collect_upay(
    *,
    doshas: list[dict[str, Any]],
    shadbala_ratios: dict[str, float | None],
    saturn_from_moon: int | None,
    dasha_lords: dict[str, list[int]],
    max_ratio: float = 1.0,
) -> dict[str, Any]:
    """Build the upay list from already-computed facts (pure function).

    doshas: [{name, severity, ...}]; shadbala_ratios: planet -> ratio;
    saturn_from_moon: house (1-12) of transiting Saturn counted from natal
    Moon, or None; dasha_lords: {"MARS": [6, 11]} for the running Maha and
    Antar lords, with the houses each lord owns.
    """
    items: list[dict[str, Any]] = []
    seen: set[str] = set()

    for d in doshas:
        info = upay_for_dosha(d.get("name", ""))
        if info is None:
            continue
        key = info["label"]
        if key in seen:
            continue
        seen.add(key)
        sev = str(d.get("severity", "medium")).lower()
        items.append({
            "trigger": {"type": "dosha", "key": key, "label": info["label"],
                        "severity": sev if sev in SEVERITY_ORDER else "medium",
                        "detail": info["meaning"]},
            "remedies": info["remedies"],
        })

    for planet, ratio in sorted(shadbala_ratios.items()):
        if ratio is None or ratio >= max_ratio:
            continue
        items.append({
            "trigger": {"type": "planet", "key": planet,
                        "label": f"{planet.capitalize()} is weak in Shadbala",
                        "severity": "high" if ratio < 0.8 else "medium",
                        "detail": f"Strength ratio {ratio:.2f} (below 1.0 means it needs extra support)."},
            "remedies": upay_for_planet(planet),
        })

    if saturn_from_moon in (12, 1, 2):
        t = TRANSIT_UPAY["sade_sati"]
        items.append({"trigger": {"type": "transit", "key": "sade_sati", "label": t["label"],
                                  "severity": "high" if saturn_from_moon == 1 else "medium",
                                  "detail": t["meaning"]}, "remedies": [dict(x) for x in t["remedies"]]})
    elif saturn_from_moon == 8:
        t = TRANSIT_UPAY["ashtama_shani"]
        items.append({"trigger": {"type": "transit", "key": "ashtama_shani", "label": t["label"],
                                  "severity": "medium", "detail": t["meaning"]},
                      "remedies": [dict(x) for x in t["remedies"]]})

    for lord, houses in dasha_lords.items():
        bad = sorted(h for h in houses if h in D.DUSTHANA)
        if not bad:
            continue
        txt = DASHA_UPAY["meaning_tpl"].format(
            lord=lord.capitalize(), houses="/".join(D.ordinal(h) for h in bad))
        items.append({"trigger": {"type": "dasha", "key": lord, "label": f"{lord.capitalize()} period: {DASHA_UPAY['label'].lower()}",
                                  "severity": "medium", "detail": txt},
                      "remedies": [dict(x) for x in DASHA_UPAY["remedies"]]})

    items.sort(key=lambda i: (SEVERITY_ORDER[i["trigger"]["severity"]], i["trigger"]["type"], i["trigger"]["key"]))
    return {"items": items, "disclaimer": DISCLAIMER}


def format_upay_lines(upay: dict[str, Any], limit: int = 4) -> list[str]:
    """Compact text lines for the AI chat prompt / summaries."""
    lines = []
    for it in upay["items"][:limit]:
        tr = it["trigger"]
        first = it["remedies"][0]["text"] if it["remedies"] else ""
        lines.append(f"{tr['label']}: {first}")
    return lines
