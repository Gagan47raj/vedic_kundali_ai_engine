"""Pydantic models for GET /profile/{id}/intraday-timing."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

Rating = Literal["Best", "Good", "Neutral", "Avoid"]


class _B(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HoraSlot(_B):
    index: int
    period: Literal["day", "night"]
    lord: str
    start: str
    end: str
    rating: Rating
    score: int
    reasons: list[str]
    functional: Literal["benefic", "malefic", "neutral"]
    rahu_kaal: bool
    current: bool


class ChoghadiyaSlot(_B):
    index: int
    period: Literal["day", "night"]
    name: str
    nature: Literal["good", "neutral", "bad"]
    note: str
    hora_lord: str
    start: str
    end: str
    rating: Rating
    score: int
    reasons: list[str]
    rahu_kaal: bool
    current: bool


class CurrentSlot(_B):
    hora: HoraSlot | None
    choghadiya: ChoghadiyaSlot | None


class BestWindow(_B):
    label: str
    start: str
    end: str
    hora_lord: str
    choghadiya: str
    score: int
    why: str


class Window(_B):
    start: str
    end: str


class PersonalFacts(_B):
    lagna_lord: str
    mahadasha: str
    antardasha: str
    functional: dict[str, str]


class IntradayResponse(_B):
    profile_id: str
    date: str
    weekday: str
    lat: float
    lng: float
    timezone: str
    sunrise: str
    sunset: str
    next_sunrise: str
    rahu_kaal: Window
    personal: PersonalFacts
    horas: list[HoraSlot]
    choghadiyas: list[ChoghadiyaSlot]
    current_slot: CurrentSlot
    best_windows_today: dict[str, BestWindow | None]
    disclaimer: str
