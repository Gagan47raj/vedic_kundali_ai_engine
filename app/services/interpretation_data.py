"""Static rule tables for the deterministic interpretation engine.

Everything here is plain data: no calculation and no LLM. The engine
composes sentences from these tables, so wording stays consistent and a
rule can be changed in exactly one place.

Language rules (same as the AI system prompt): soft, probabilistic
phrasing ("tends to", "traditionally"), never fatalistic.
"""

from __future__ import annotations

ENGINE_VERSION = "1.0"

PLANETS: tuple[str, ...] = (
    "SUN", "MOON", "MARS", "MERCURY", "JUPITER", "VENUS", "SATURN",
    "RAHU", "KETU",
)

# ---------------------------------------------------------------------------
# Planets
# ---------------------------------------------------------------------------
# nature: "benefic" | "malefic" | "mixed"   (traditional classification)

PLANET_PROFILE: dict[str, dict] = {
    "SUN": {
        "nature": "malefic",
        "keywords": "authority, confidence, vitality, father figures, recognition",
        "agenda": "identity, authority and recognition",
    },
    "MOON": {
        "nature": "benefic",
        "keywords": "mind, emotions, mother, comfort, public connection",
        "agenda": "emotional well-being, home and the public",
    },
    "MARS": {
        "nature": "malefic",
        "keywords": "drive, courage, action, competition, siblings, property",
        "agenda": "action, courage and competition",
    },
    "MERCURY": {
        "nature": "mixed",
        "keywords": "intellect, communication, business, learning, analysis",
        "agenda": "learning, communication and trade",
    },
    "JUPITER": {
        "nature": "benefic",
        "keywords": "wisdom, growth, teachers, children, fortune, ethics",
        "agenda": "growth, wisdom and good fortune",
    },
    "VENUS": {
        "nature": "benefic",
        "keywords": "love, partnership, comfort, art, luxury, vehicles",
        "agenda": "relationships, comfort and the arts",
    },
    "SATURN": {
        "nature": "malefic",
        "keywords": "discipline, responsibility, delay, endurance, service",
        "agenda": "discipline, responsibility and long-term effort",
    },
    "RAHU": {
        "nature": "malefic",
        "keywords": "ambition, the unconventional, foreign things, sudden change",
        "agenda": "ambition, unconventional paths and sudden shifts",
    },
    "KETU": {
        "nature": "malefic",
        "keywords": "detachment, spirituality, past-life skills, withdrawal",
        "agenda": "detachment, introspection and letting go",
    },
}

# ---------------------------------------------------------------------------
# Houses
# ---------------------------------------------------------------------------
# short: used inside headlines ("... plays out through Career & status")
# theme: full theme line shown on the card

HOUSE_PROFILE: dict[int, dict] = {
    1: {"short": "self & health", "theme": "Self, Body & Personality",
        "keywords": "body, temperament, first impressions, vitality"},
    2: {"short": "wealth & family", "theme": "Wealth, Family & Speech",
        "keywords": "savings, family values, speech, food"},
    3: {"short": "effort & communication", "theme": "Courage, Effort & Siblings",
        "keywords": "initiative, siblings, short travel, skills, media"},
    4: {"short": "home & peace of mind", "theme": "Home, Mother & Inner Peace",
        "keywords": "property, vehicles, education base, emotional security"},
    5: {"short": "creativity & children", "theme": "Intelligence, Children & Creativity",
        "keywords": "learning, romance, children, speculation, merit"},
    6: {"short": "work, service & obstacles", "theme": "Service, Health & Obstacles",
        "keywords": "daily work, competition, debts, illness, routine"},
    7: {"short": "marriage & partnerships", "theme": "Marriage, Partnerships & Contracts",
        "keywords": "spouse, business partners, contracts, public dealings"},
    8: {"short": "change & the hidden", "theme": "Transformation, Longevity & the Hidden",
        "keywords": "sudden events, inheritance, research, secrets"},
    9: {"short": "fortune & higher learning", "theme": "Fortune, Dharma & Higher Learning",
        "keywords": "luck, teachers, father, long journeys, beliefs"},
    10: {"short": "career & status", "theme": "Career, Status & Public Life",
         "keywords": "profession, reputation, authority, achievements"},
    11: {"short": "gains & networks", "theme": "Gains, Friends & Aspirations",
         "keywords": "income, networks, elder siblings, fulfilment of goals"},
    12: {"short": "losses, rest & foreign lands", "theme": "Expenses, Rest & Foreign Lands",
         "keywords": "spending, isolation, sleep, foreign settlement, spirituality"},
}

KENDRA = {1, 4, 7, 10}
TRIKONA = {1, 5, 9}
DUSTHANA = {6, 8, 12}
UPACHAYA = {3, 6, 10, 11}

# What it means when the lord of house A sits in house B (by B's category).
LORD_PLACEMENT_FLAVOUR: dict[str, str] = {
    "own": "stays in its own house, which tends to protect and focus those matters",
    "trikona": "sits in a trikona (house of fortune), which tends to bring support and good timing",
    "kendra": "sits in a kendra (house of action), which tends to make these matters visible and active",
    "dusthana": "sits in a dusthana (house of challenge), which tends to ask for extra effort, patience or a change of approach here",
    "wealth": "sits in a house of resources, which tends to link these matters with income and assets",
    "effort": "sits in the house of effort, which tends to reward initiative and persistence",
}

ORDINAL = {1: "1st", 2: "2nd", 3: "3rd"}


def ordinal(n: int) -> str:
    return ORDINAL.get(n, f"{n}th")


# Notable classical placements. (planet, house) -> sentence.
# Used in addition to the generic composed sentence.
PLANET_IN_HOUSE_NOTES: dict[tuple[str, int], str] = {
    ("SUN", 1): "Traditionally gives a strong sense of self and leadership; ego needs balance.",
    ("SUN", 10): "Traditionally a strong placement for authority, government or leadership roles.",
    ("MOON", 4): "Traditionally gives emotional security and a strong attachment to home and mother.",
    ("MOON", 10): "Traditionally links career with the public, care or nurturing fields.",
    ("MARS", 1): "Gives energy and boldness; patience and temper need conscious care.",
    ("MARS", 7): "Part of the traditional Manglik pattern; partnerships benefit from open, patient communication.",
    ("MARS", 10): "Traditionally supports drive, engineering, defence or competitive careers.",
    ("MERCURY", 10): "Traditionally supports careers in business, communication, analysis or teaching.",
    ("JUPITER", 1): "Traditionally protective for the person; brings optimism and a teaching nature.",
    ("JUPITER", 5): "Traditionally supports learning, good judgement and children.",
    ("JUPITER", 9): "Traditionally one of the most auspicious placements for fortune and guidance.",
    ("JUPITER", 10): "Traditionally supports respected, advisory or teaching careers.",
    ("VENUS", 7): "Traditionally supports harmony, attraction and partnership.",
    ("VENUS", 4): "Traditionally supports comfort, a pleasant home and vehicles.",
    ("SATURN", 1): "Gives maturity and discipline early on; confidence tends to build slowly.",
    ("SATURN", 7): "Traditionally indicates a slower, more serious approach to partnership.",
    ("SATURN", 10): "Traditionally rewards sustained hard work with steady, lasting career growth.",
    ("SATURN", 3): "Traditionally gives persistence and a disciplined approach to effort.",
    ("RAHU", 1): "Can bring an unconventional personality and a strong drive to stand out.",
    ("RAHU", 10): "Can bring ambition and unconventional or foreign-linked career paths.",
    ("RAHU", 7): "Can bring unusual or cross-cultural partnerships; clarity in agreements matters.",
    ("KETU", 1): "Can give a reserved, introspective nature.",
    ("KETU", 12): "Traditionally supports spirituality and detachment.",
    ("KETU", 7): "Partnerships may feel karmic or detached; open communication helps.",
}

# How aspects from Jupiter / Saturn / Mars are described on a house.
ASPECT_TEXT: dict[str, dict] = {
    "JUPITER": {
        "tone": "supportive",
        "text": "Jupiter's aspect tends to protect and expand this house's matters.",
    },
    "SATURN": {
        "tone": "demanding",
        "text": "Saturn's aspect tends to add responsibility, structure and some delay to this house.",
    },
    "MARS": {
        "tone": "intense",
        "text": "Mars' aspect tends to add drive and intensity, and occasionally friction.",
    },
}
KEY_ASPECTORS = ("JUPITER", "SATURN", "MARS")

# ---------------------------------------------------------------------------
# Avastha
# ---------------------------------------------------------------------------

BALADI_TEXT: dict[str, dict] = {
    "Bala": {
        "age": "infant",
        "text": "Delivers results in a young, still-developing way: potential is there but outcomes tend to be partial or slow to mature.",
    },
    "Kumara": {
        "age": "adolescent",
        "text": "Delivers energetically but unevenly: good results with some inconsistency while it matures.",
    },
    "Yuva": {
        "age": "prime",
        "text": "At full strength: tends to deliver its results in a confident, complete way.",
    },
    "Vriddha": {
        "age": "elder",
        "text": "Delivers in a slower, more experienced way: results come with effort and are often later in life.",
    },
    "Mrita": {
        "age": "exhausted",
        "text": "At the very edge of the sign, so its results tend to be muted and may need conscious support.",
    },
}

DEEPTHADI_TEXT: dict[str, str] = {
    "Deepta": "Radiant: strongly placed, tends to give clear and confident results.",
    "Swastha": "Comfortable: in its own sign, tends to be stable and self-reliant.",
    "Mudita": "Happy: in a friend's sign, tends to be supported and cooperative.",
    "Shanta": "Calm: in a neutral setting, results tend to be steady and moderate.",
    "Peedita": "Pressured: in an enemy's sign, results may come with friction and extra effort.",
    "Khala": "Weakened: debilitated, asking for extra effort and conscious learning in its areas.",
}

# ---------------------------------------------------------------------------
# Shadbala
# ---------------------------------------------------------------------------

# Classical minimum strength in rupas (BPHS). Sun: some texts use 5.0.
SHADBALA_MIN_CLASSICAL: dict[str, float] = {
    "SUN": 6.5, "MOON": 6.0, "MARS": 5.0, "MERCURY": 7.0,
    "JUPITER": 6.5, "VENUS": 5.5, "SATURN": 5.0,
}

# The app's Shadbala is "simplified_1.0": each of the six components is
# 0-1, so the total tops out at 6.0 (not at ~10+ rupas). To compare it
# fairly, classical minimums are scaled so their average maps to the
# midpoint (3.0) of the simplified range. Swap this out if/when a
# classical Shadbala is implemented.
SIMPLIFIED_METHODS = {"simplified_1.0"}
SIMPLIFIED_MAX_TOTAL = 6.0

# (upper bound exclusive, code, label)
SHADBALA_BANDS: tuple[tuple[float, str, str], ...] = (
    (0.8, "very_weak", "Significantly weak"),
    (1.0, "weak", "Marginally weak"),
    (1.5, "strong", "Adequately strong"),
    (float("inf"), "very_strong", "Exceptionally strong"),
)

SHADBALA_COMPONENT_TEXT: dict[str, str] = {
    "sthana_bala": "Positional strength: how comfortable the sign and house are.",
    "dig_bala": "Directional strength: strength from the house direction the planet occupies.",
    "kala_bala": "Temporal strength: strength from the time of birth.",
    "cheshta_bala": "Motional strength: strength from the planet's speed and direction of motion.",
    "naisargika_bala": "Natural strength: the planet's built-in baseline strength.",
    "drik_bala": "Aspectual strength: support or pressure from aspects received.",
}

# ---------------------------------------------------------------------------
# Vimsopaka
# ---------------------------------------------------------------------------

VIMSOPAKA_THRESHOLD = 10.0
VIMSOPAKA_VARGAS = ("d1", "d2", "d3", "d9", "d12", "d30")

# ---------------------------------------------------------------------------
# Age-based milestone rules (applied to past antardashas)
# ---------------------------------------------------------------------------
# Each rule: age window, label, tag, which planets / lordships activate it.

AGE_RULES: tuple[dict, ...] = (
    {
        "tag": "health_injury",
        "label": "Health / injury sensitivity",
        "ages": (0, 15),
        "planets": {"MARS", "KETU", "SATURN"},
        "houses": {1, 6, 8},
        "text": "Mars, Ketu or Saturn influenced the 1st, 6th or 8th house in this window. "
                "Traditionally this is linked with health sensitivity or minor injuries in childhood.",
    },
    {
        "tag": "education_shift",
        "label": "Education / stream change",
        "ages": (16, 25),
        "planets": {"RAHU", "MERCURY", "JUPITER"},
        "lord_of": {4, 9, 10},
        "text": "A lord of the 4th, 9th or 10th house, or Rahu / Mercury / Jupiter, was active. "
                "Traditionally this is linked with changes in education, stream or direction.",
    },
    {
        "tag": "career_start",
        "label": "Career start",
        "ages": (20, 32),
        "planets": {"SATURN", "SUN"},
        "lord_of": {10},
        "houses": {10},
        "text": "The 10th lord, or Saturn / Sun placed in or influencing the 10th, was active. "
                "Traditionally this is linked with starting or establishing a career.",
    },
    {
        "tag": "relationship",
        "label": "Relationship / marriage window",
        "ages": (21, 35),
        "planets": {"VENUS", "JUPITER"},
        "lord_of": {7},
        "houses": {7},
        "text": "The 7th lord, or Venus / Jupiter placed in or influencing the 7th, was active. "
                "Traditionally this is linked with relationships or marriage.",
    },
)

# ---------------------------------------------------------------------------
# Glossary (plain-English definitions shown in the panel)
# ---------------------------------------------------------------------------

GLOSSARY: dict[str, dict] = {
    "natal": {
        "term": "Natal chart (D1)",
        "text": "Your natal chart is a permanent snapshot of the sky at your birth: your baseline wiring. "
                "It does not change. Transits (Gochar) are the planets' live positions today, "
                "and they interact with this baseline.",
    },
    "transit": {
        "term": "Transit (Gochar)",
        "text": "Where the planets are right now. Transits are read against your natal chart.",
    },
    "dasha": {
        "term": "Dasha",
        "text": "A planetary period system (Vimshottari). Your life is divided into Mahadashas, "
                "each split into Antardashas and Pratyantardashas. The running planet's house "
                "ownership and placement colour the themes of that time.",
    },
    "exalted": {
        "term": "Exalted",
        "text": "A planet in the sign where it is traditionally strongest. It tends to deliver its results easily.",
    },
    "own_sign": {
        "term": "Own sign",
        "text": "A planet in a sign it rules. It is comfortable and tends to act reliably.",
    },
    "mool_trikona": {
        "term": "Mool Trikona",
        "text": "A special part of a sign where a planet is especially effective, just below exaltation in strength.",
    },
    "debilitated": {
        "term": "Debilitated",
        "text": "A planet in the sign where it is traditionally least comfortable. This is not a 'bad planet': "
                "it usually means the matters it governs ask for extra effort and bring lessons, "
                "and many people turn this into hard-won skill.",
    },
    "neecha_bhanga": {
        "term": "Neecha Bhanga",
        "text": "Cancellation of debilitation. When certain supporting conditions exist, "
                "the difficulty of a debilitated planet is traditionally softened.",
    },
    "combust": {
        "term": "Combust",
        "text": "A planet very close to the Sun is 'burnt' by its glare: its significations can feel "
                "overshadowed or harder to express independently.",
    },
    "retrograde": {
        "term": "Retrograde",
        "text": "A planet appearing to move backwards. Traditionally it turns the planet's energy inward: "
                "results can be delayed, repeated or reconsidered before they land.",
    },
    "avastha": {
        "term": "Avastha",
        "text": "A planet's 'state'. Baladi avastha describes its age-like state from the degree in the sign "
                "(Bala, Kumara, Yuva, Vriddha, Mrita), and Deepthadi avastha its mood from its dignity.",
    },
    "shadbala": {
        "term": "Shadbala",
        "text": "Six-fold strength: positional, directional, temporal, motional, natural and aspectual. "
                "It measures the raw strength of a planet in your main chart. "
                "Here it is shown on the app's simplified scale.",
    },
    "vimsopaka": {
        "term": "Vimsopaka Bala",
        "text": "A 20-point score for how consistently a planet is well placed across divisional charts "
                "(D1, D2, D3, D9, D12, D30). Shadbala is strength in the main chart; "
                "Vimsopaka is consistency across the divisions.",
    },
    "house_lord": {
        "term": "House lord",
        "text": "The planet that rules the sign on a house. Where the lord sits shows where that "
                "house's matters tend to play out.",
    },
    "kendra_trikona_dusthana": {
        "term": "Kendra, Trikona, Dusthana",
        "text": "Kendras (1, 4, 7, 10) are houses of action; trikonas (1, 5, 9) are houses of fortune; "
                "dusthanas (6, 8, 12) are houses of challenge and transformation.",
    },
}
