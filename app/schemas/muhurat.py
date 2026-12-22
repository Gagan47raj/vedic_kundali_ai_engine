"""Pydantic models for the Muhurat finder and Upay APIs."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

EventType = Literal["business_start", "travel", "purchase", "education", "agreement"]


class MuhuratRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: EventType
    start_date: date
    end_date: date
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def _check(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        if (self.end_date - self.start_date).days + 1 > 31:
            raise ValueError("Date range is limited to 31 days")
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Provide both lat and lng, or neither")
        return self


class Chip(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str
    tone: Literal["good", "warn", "bad"]


class MuhuratWindow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date: str
    weekday: str
    start_time: str
    end_time: str
    score: int
    reason: str
    chips: list[Chip]
    rahu_kaal: dict[str, str]


class MuhuratResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_type: EventType
    event_label: str
    start_date: str
    end_date: str
    lat: float
    lng: float
    timezone: str
    natal_moon_nakshatra: str
    windows: list[MuhuratWindow]
    skipped_dates: list[str]
    disclaimer: str


class Remedy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Literal["habit", "charity", "mantra", "lifestyle"]
    text: str


class UpayTrigger(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["dosha", "planet", "transit", "dasha"]
    key: str
    label: str
    severity: Literal["high", "medium", "low"]
    detail: str


class UpayItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trigger: UpayTrigger
    remedies: list[Remedy]


class UpayResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile_id: str
    items: list[UpayItem]
    disclaimer: str
