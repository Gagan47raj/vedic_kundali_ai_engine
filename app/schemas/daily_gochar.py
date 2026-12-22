"""Pydantic models for GET /profile/{id}/daily-gochar."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class _B(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InsightText(_B):
    headline: str
    focus_area: str
    caution: str
    mantra_or_tip: str
    source: Literal["llm", "template"]


class Insight(_B):
    en: InsightText
    hinglish: InsightText


class Panchang(_B):
    vara: str
    vara_lord: str
    tithi: str
    tithi_number: int
    nakshatra: str
    nakshatra_pada: int
    yoga: str
    karana: str


class MoonTransit(_B):
    sign: str
    house_from_lagna: int
    house_from_natal_moon: int
    chandrabala: Literal["good", "mixed", "weak"]
    tarabala: str
    tarabala_quality: Literal["good", "mixed", "weak"]


class TransitRow(_B):
    planet: str
    sign: str
    house: int
    retrograde: bool


class DailyGocharResponse(_B):
    profile_id: str
    date: str
    timezone: str
    as_of: str
    panchang: Panchang
    moon: MoonTransit
    transits: list[TransitRow]
    conjunctions: list[dict[str, Any]]
    aspects: list[dict[str, Any]]
    dasha: dict[str, str]
    highlights: list[str]
    insight: Insight
    insight_source: Literal["llm", "template"]
    ask_ai: dict[str, Any]
