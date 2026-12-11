"""Rules-first intent classification and data-requirement selection.

Phase 1 implements a deterministic classifier. It is deliberately simple:
- No LLM call.
- No service call.
- Pure function: question + language -> IntentResolution.

Phase 6 workflows will consume the resolved requirements to fetch exactly
the data they need via the tool registry. The classifier must remain
cheap because it runs on every chat turn.

Hinglish/Hindi coverage is keyword-based for Phase 1. Phase 6 may add an
LLM-assisted fallback, but only as a second pass.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Intent = Literal[
    "marriage_analysis",
    "career_analysis",
    "planet_analysis",
    "dasha_analysis",
    "yearly_forecast",
    "yoga_analysis",
    "transit_analysis",
    "general_question",
]


class DataRequirement(BaseModel):
    """The minimum data needed to answer a question.

    Flags are boolean and independent; the resolver returns the minimal
    sufficient set, not every available dataset.
    """

    model_config = ConfigDict(extra="forbid")

    needs_d1: bool = True
    needs_d9: bool = False
    needs_d10: bool = False
    needs_active_dasha: bool = False
    needs_dasha_timeline: bool = False
    needs_transit_houses: bool = False
    needs_transit_timeline: bool = False
    needs_planetary_analysis: bool = False
    needs_yogas_doshas: bool = False
    target_planets: list[str] = Field(default_factory=list)


class IntentResolution(BaseModel):
    """Classifier output."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    confidence: float = Field(ge=0.0, le=1.0)
    language: str
    requirements: DataRequirement
    matched_keywords: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Keyword tables (English + Hindi/Hinglish)
# ---------------------------------------------------------------------------

_MARRIAGE_KEYWORDS = [
    "marriage", "married", "shaadi", "shadi", "vivah", "spouse", "wife",
    "husband", "love life", "relationship", "partner", "pyaar", "rishta",
    "7th house", "seventh house", "d9", "navamsa",
]

_CAREER_KEYWORDS = [
    "career", "job", "profession", "work", "naukri", "kaam", "promotion",
    "business", "10th house", "tenth house", "d10", "dashamsha",
]

_DASHA_KEYWORDS = [
    "dasha", "dasa", "mahadasha", "antardasha", "pratyantardasha",
    "period", "current period", "chal raha", "abhi kya",
]

_YEARLY_KEYWORDS = [
    "next year", "this year", "annual", "yearly", "forecast",
    "agle saal", "is saal", "2025", "2026", "2027",
]

_YOGA_KEYWORDS = [
    "yoga", "yogas", "raj yoga", "raja yoga", "dhana yoga", "dosha",
    "kaal sarp", "manglik", "pitra dosha", "grahan dosha",
]

_TRANSIT_KEYWORDS = [
    "transit", "gochar", "current transit", "saturn transit",
    "jupiter transit", "rahu transit", "ketu transit",
]

_PLANET_KEYWORDS = [
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn",
    "rahu", "ketu", "surya", "chandra", "mangal", "budh", "guru",
    "shukra", "shani",
]

# Approximate planet-name map for target_planets extraction.
_PLANET_ALIASES = {
    "sun": "SUN", "surya": "SUN",
    "moon": "MOON", "chandra": "MOON",
    "mars": "MARS", "mangal": "MARS",
    "mercury": "MERCURY", "budh": "MERCURY",
    "jupiter": "JUPITER", "guru": "JUPITER",
    "venus": "VENUS", "shukra": "VENUS",
    "saturn": "SATURN", "shani": "SATURN",
    "rahu": "RAHU", "ketu": "KETU",
}


def _contains_any(text: str, keywords: list[str]) -> list[str]:
    return [k for k in keywords if k in text]


def _detect_language(text: str) -> str:
    """Coarse language detection.

    Devanagari presence -> 'hi'. Presence of common Hinglish tokens with
    Latin script -> 'hinglish'. Otherwise 'en'.
    """
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "hi"
    hinglish_markers = (
        "kya", "kaise", "mujhe", "mera", "meri", "hoga", "hogi",
        "kab", "acha", "nahi", "hai",
    )
    if any(marker in text for marker in hinglish_markers):
        return "hinglish"
    return "en"


def _extract_planets(text: str) -> list[str]:
    found: list[str] = []
    for alias, canonical in _PLANET_ALIASES.items():
        if alias in text and canonical not in found:
            found.append(canonical)
    return found


def resolve_intent(question: str, requested_language: str = "auto") -> IntentResolution:
    """Classify the question and choose the minimal required data.

    Parameters
    ----------
    question:
        Raw user message. Caller must already enforce length limits.
    requested_language:
        "auto" (default), "en", "hi", or "hinglish".

    Returns
    -------
    IntentResolution
        Never raises for normal input. Empty/whitespace questions resolve
        to general_question with confidence 0.0.
    """
    text = (question or "").strip().lower()
    language = (
        _detect_language(text) if requested_language == "auto" else requested_language
    )

    if not text:
        return IntentResolution(
            intent="general_question",
            confidence=0.0,
            language=language,
            requirements=DataRequirement(needs_d1=True),
            matched_keywords=[],
        )

    marriage = _contains_any(text, _MARRIAGE_KEYWORDS)
    career = _contains_any(text, _CAREER_KEYWORDS)
    dasha = _contains_any(text, _DASHA_KEYWORDS)
    yearly = _contains_any(text, _YEARLY_KEYWORDS)
    yoga = _contains_any(text, _YOGA_KEYWORDS)
    transit = _contains_any(text, _TRANSIT_KEYWORDS)
    planet_hits = _extract_planets(text)

    # Priority: specific topical intents beat generic ones.
    if marriage:
        return IntentResolution(
            intent="marriage_analysis",
            confidence=0.85,
            language=language,
            requirements=DataRequirement(
                needs_d1=True,
                needs_d9=True,
                needs_active_dasha=True,
                needs_dasha_timeline=True,
                needs_transit_houses=True,
            ),
            matched_keywords=marriage,
        )

    if career:
        return IntentResolution(
            intent="career_analysis",
            confidence=0.85,
            language=language,
            requirements=DataRequirement(
                needs_d1=True,
                needs_d10=True,
                needs_active_dasha=True,
                needs_transit_houses=True,
            ),
            matched_keywords=career,
        )

    if yoga:
        return IntentResolution(
            intent="yoga_analysis",
            confidence=0.8,
            language=language,
            requirements=DataRequirement(
                needs_d1=True,
                needs_yogas_doshas=True,
                needs_planetary_analysis=True,
            ),
            matched_keywords=yoga,
        )

    if dasha:
        return IntentResolution(
            intent="dasha_analysis",
            confidence=0.8,
            language=language,
            requirements=DataRequirement(
                needs_d1=True,
                needs_active_dasha=True,
                needs_planetary_analysis=True,
            ),
            matched_keywords=dasha,
        )

    if yearly:
        return IntentResolution(
            intent="yearly_forecast",
            confidence=0.75,
            language=language,
            requirements=DataRequirement(
                needs_d1=True,
                needs_active_dasha=True,
                needs_dasha_timeline=True,
                needs_transit_houses=True,
                needs_transit_timeline=True,
            ),
            matched_keywords=yearly,
        )

    if transit:
        return IntentResolution(
            intent="transit_analysis",
            confidence=0.75,
            language=language,
            requirements=DataRequirement(
                needs_d1=True,
                needs_transit_houses=True,
            ),
            matched_keywords=transit,
        )

    if planet_hits:
        return IntentResolution(
            intent="planet_analysis",
            confidence=0.7,
            language=language,
            requirements=DataRequirement(
                needs_d1=True,
                needs_planetary_analysis=True,
                target_planets=planet_hits,
            ),
            matched_keywords=planet_hits,
        )

    return IntentResolution(
        intent="general_question",
        confidence=0.4,
        language=language,
        requirements=DataRequirement(needs_d1=True),
        matched_keywords=[],
    )