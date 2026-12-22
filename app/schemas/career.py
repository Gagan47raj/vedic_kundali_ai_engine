"""Pydantic response models for the Career Alignment API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CareerScores(_Base):
    job_score: float
    business_score: float
    freelance_score: float


class CareerStrength(_Base):
    job: float
    business: float
    freelance: float


class SavHouse(_Base):
    house: int
    sign: str
    bindus: int
    verdict: str


class IndustryDomain(_Base):
    domain: str
    weight: float
    because: str


class DashaOutlook(_Base):
    mahadasha: str
    antardasha: str
    flags: list[dict[str, str]]
    summary: str


class AskAICard(_Base):
    question: str
    context: dict[str, Any]


class CareerAlignmentResponse(_Base):
    engine_version: str
    profile_id: str
    generated_at: str
    scores: CareerScores
    strength: CareerStrength
    primary_recommendation: str
    primary_label: str
    secondary: str | None
    balanced: bool
    summary: str
    reasons: dict[str, list[str]]
    sav: list[SavHouse]
    tenth_house: dict[str, Any]
    dashamsha: dict[str, Any]
    domains: list[IndustryDomain]
    dasha: DashaOutlook
    disclaimer: str
    ask_ai: AskAICard
