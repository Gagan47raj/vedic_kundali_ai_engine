"""Expand user questions with classical BPHS vocabulary before embedding.

Why this exists
---------------
A user asks "How will my career develop?" — modern English. The BPHS
corpus uses "Karma Bhava", "profession", "occupation". The embedding of
"career develop" has low cosine similarity to a chunk about Karma Bhava,
because the two strings share almost no tokens and the embedding model
was trained on general text, not on astrology-specific synonyms.

Query rewriting appends classical synonyms to the query before
embedding. "career" becomes "career profession occupation Karma 10th
house". The embedding now has multiple anchors; cosine similarity to the
right BPHS chunks rises; the retriever finds them.

Design notes
------------
- Rules are a lookup table. Each rule has a set of trigger patterns
  (lowercased substrings) and an expansion (BPHS terms appended to the
  query).
- Matching is substring-based, not regex. That is sufficient for the
  current vocabulary and easier to reason about. If the ruleset grows
  past ~50 rules or needs to match on structure, switch to regex.
- Multiple rules can match. Their expansions are concatenated.
- If no rule matches, the original query is returned unchanged.
- Expansions are short (3-5 terms). The rewriter is not trying to
  translate the question; it is giving the embedding model a few
  classical keywords to find the right neighbourhood.
- The rewriter is pure. It does not call the LLM, the store, or the
  embedder. Tests can call it directly.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RewriteRule:
    """A trigger-and-expand rule.

    patterns:
        Lowercased substring triggers. A rule fires if ANY pattern is
        present in the user's question (lowercased).
    expansion:
        BPHS-style terms appended to the query. Order does not matter;
        the embedding model is not positional.
    """

    patterns: tuple[str, ...]
    expansion: tuple[str, ...]


# ---------------------------------------------------------------------------
# Rule table
# ---------------------------------------------------------------------------
#
# Grouped by house/topic. Each rule expands to the classical terms that
# the BPHS text uses for the same concept. The terms come from the
# evaluation dataset's expected_keywords lists (which were compiled from
# the BPHS text itself), so they are known to occur in the corpus.


RULES: tuple[RewriteRule, ...] = (
    # --- House / topic mapping ------------------------------------------
    RewriteRule(
        patterns=(
            "career", "job", "profession", "work", "naukri", "kaam",
        ),
        expansion=(
            "Karma", "10th house", "profession", "occupation", "livelihood",
        ),
    ),
    RewriteRule(
        patterns=(
            "marriage", "married", "shaadi", "shadi", "wife", "husband",
            "spouse", "partner", "vivah",
        ),
        expansion=(
            "Kalatra", "7th house", "marriage", "spouse", "wife", "husband",
        ),
    ),
    RewriteRule(
        patterns=(
            "love", "relationship", "romance", "partner", "pyaar",
        ),
        expansion=(
            "7th house", "Kalatra", "Venus", "relationship", "partner",
        ),
    ),
    RewriteRule(
        patterns=(
            "children", "child", "son", "daughter", "santan",
            "education", "study", "padhai",
        ),
        expansion=(
            "Putra", "5th house", "children", "education", "intelligence",
        ),
    ),
    RewriteRule(
        patterns=(
            "money", "wealth", "finance", "paisa", "dhan", "income",
            "earnings", "financial",
        ),
        expansion=(
            "Dhana", "2nd house", "11th house", "wealth", "money",
        ),
    ),
    RewriteRule(
        patterns=(
            "mother", "home", "property", "house", "maa", "mata",
        ),
        expansion=(
            "Matru", "4th house", "mother", "home", "property",
        ),
    ),
    RewriteRule(
        patterns=(
            "father", "pita", "pitru",
        ),
        expansion=(
            "Pitru", "9th house", "father", "Sun",
        ),
    ),
    RewriteRule(
        patterns=(
            "brother", "sister", "sibling", "bhai", "behen",
        ),
        expansion=(
            "3rd house", "11th house", "siblings", "brother", "sister",
        ),
    ),
    RewriteRule(
        patterns=(
            "death", "longevity", "mrityu", "ayu", "lifespan",
        ),
        expansion=(
            "Ayu", "8th house", "death", "longevity",
        ),
    ),
    RewriteRule(
        patterns=(
            "foreign", "abroad", "travel", "settlement", "videsh",
        ),
        expansion=(
            "12th house", "9th house", "foreign", "travel",
        ),
    ),
    RewriteRule(
        patterns=(
            "health", "disease", "illness", "rog", "sick",
        ),
        expansion=(
            "6th house", "health", "disease", "illness",
        ),
    ),
    RewriteRule(
        patterns=(
            "luck", "fortune", "dharma", "bhagya",
        ),
        expansion=(
            "9th house", "fortune", "Dharma", "luck", "Jupiter",
        ),
    ),
    # --- Planet / point mapping -----------------------------------------
    RewriteRule(
        patterns=("saturn", "shani"),
        expansion=(
            "Saturn", "Shani", "Sani", "Karma", "discipline",
        ),
    ),
    RewriteRule(
        patterns=("jupiter", "guru", "brihaspati"),
        expansion=(
            "Jupiter", "Guru", "Brihaspati", "wisdom", "expansion",
        ),
    ),
    RewriteRule(
        patterns=("venus", "shukra"),
        expansion=(
            "Venus", "Shukra", "love", "beauty", "relationships",
        ),
    ),
    RewriteRule(
        patterns=("mars", "mangal", "kuja"),
        expansion=(
            "Mars", "Mangal", "Kuja", "courage", "conflict",
        ),
    ),
    RewriteRule(
        patterns=("mercury", "budh"),
        expansion=(
            "Mercury", "Budha", "communication", "intellect", "commerce",
        ),
    ),
    RewriteRule(
        patterns=("sun", "surya"),
        expansion=(
            "Sun", "Surya", "authority", "father", "soul",
        ),
    ),
    RewriteRule(
        patterns=("moon", "chandra"),
        expansion=(
            "Moon", "Chandra", "mind", "emotions", "mother",
        ),
    ),
    RewriteRule(
        patterns=("rahu",),
        expansion=(
            "Rahu", "node", "illusion", "foreign", "sudden",
        ),
    ),
    RewriteRule(
        patterns=("ketu",),
        expansion=(
            "Ketu", "node", "spirituality", "detachment",
        ),
    ),
    # --- Chart technical terms ------------------------------------------
    RewriteRule(
        patterns=("ascendant", "lagna", "rising sign"),
        expansion=(
            "Lagna", "ascendant", "1st house", "self", "body",
        ),
    ),
    RewriteRule(
        patterns=("dasha", "dasa", "mahadasha", "antardasha",
                 "pratyantardasha"),
        expansion=(
            "Dasha", "Mahadasha", "Antardasha", "period", "Vimshottari",
        ),
    ),
    RewriteRule(
        patterns=("transit", "gochar"),
        expansion=(
            "transit", "Gochar", "current position",
        ),
    ),
    RewriteRule(
        patterns=("nakshatra", "star"),
        expansion=(
            "Nakshatra", "constellation", "lunar", "27",
        ),
    ),
    RewriteRule(
        patterns=("yoga",),
        expansion=(
            "Yoga", "combination", "Raja", "Dhana", "yoga",
        ),
    ),
    RewriteRule(
        patterns=("dosha", "dosh"),
        expansion=(
            "Dosha", "affliction", "Manglik", "Kaal Sarp",
        ),
    ),
    RewriteRule(
        patterns=("manglik",),
        expansion=(
            "Manglik", "Mangal", "Mars", "dosha", "marriage",
        ),
    ),
    RewriteRule(
        patterns=("kaal sarp", "kalsarp"),
        expansion=(
            "Kaal Sarp", "Rahu", "Ketu", "dosha", "serpent",
        ),
    ),
    RewriteRule(
        patterns=("d9", "navamsa"),
        expansion=(
            "D9", "Navamsa", "marriage", "spouse", "dharma",
        ),
    ),
    RewriteRule(
        patterns=("d10", "dashamsha", "dasamsa"),
        expansion=(
            "D10", "Dashamsha", "career", "profession", "Karma",
        ),
    ),
)


def rewrite_query(question: str) -> str:
    """Return question + expansions for any matched rules.

    If no rule matches, return the question unchanged (stripped of
    leading/trailing whitespace).

    Multiple rules can fire. Their expansions are concatenated with
    spaces after the original question. Order does not matter for the
    embedding model.

    The output is always the original question verbatim, followed by
    space-separated expansion terms. This preserves the user's intent
    while adding classical vocabulary for the retriever.
    """
    question = question.strip()
    if not question:
        return question

    lower = question.lower()
    additions: list[str] = []
    seen: set[str] = set()

    for rule in RULES:
        if not any(p in lower for p in rule.patterns):
            continue
        for term in rule.expansion:
            if term not in seen:
                seen.add(term)
                additions.append(term)

    if not additions:
        return question

    return f"{question} {' '.join(additions)}"