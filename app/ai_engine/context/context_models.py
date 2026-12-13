"""Pydantic models describing the structured context handed to the LLM.

These models ADAPT the existing API response schemas — they do not
redefine them. The API schemas (app.schemas.chart, .dasha, .transit)
remain the source of truth for what the backend calculates. Context
models pick only the fields the LLM needs, normalize date types, and
record what data was used.

Rationale for a separate model:
- Not every response field should reach the LLM (e.g., raw longitudes
  add noise; we keep them only where they aid interpretation).
- Transit dates arrive as ISO strings; we normalize to aware datetimes
  with a stable representation before the LLM sees them.
- extra="forbid" prevents silent drift if a schema field is renamed.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Calculation metadata
# ---------------------------------------------------------------------------


class CalculationMetadata(BaseModel):
    """Provenance for the context: conventions and when it was assembled."""

    model_config = ConfigDict(extra="forbid")

    context_version: str = "1.0"
    generated_at: datetime
    timezone: str
    ayanamsa: str
    house_system: str
    zodiac: str
    node_type: str


# ---------------------------------------------------------------------------
# Natal chart (D1)
# ---------------------------------------------------------------------------


class AscendantContext(BaseModel):
    """Ascendant placement, condensed."""

    model_config = ConfigDict(extra="forbid")

    sign_index: int
    sign_name: str
    degree_in_sign: float


class DignityContext(BaseModel):
    """Dignity summary. Raw 'states' list is dropped — the LLM needs
    the human-readable primary and the boolean flags."""

    model_config = ConfigDict(extra="forbid")

    primary: str
    is_exalted: bool
    is_debilitated: bool
    is_own_sign: bool
    is_mool_trikona: bool


class CombustionContext(BaseModel):
    """Combustion summary. 'separation' and 'orb' dropped as noise."""

    model_config = ConfigDict(extra="forbid")

    is_combust: bool
    reason: str


class PlanetContext(BaseModel):
    """Condensed planet placement.

    Drops raw 'longitude' — the sign + degree + nakshatra are what the LLM
    interprets. Keeps is_retrograde and combustion because they modify
    interpretation. Dignity is summarized, not copied verbatim.
    """

    model_config = ConfigDict(extra="forbid")

    graha: str
    sign_index: int
    sign_name: str
    degree_in_sign: float
    house_number: int
    nakshatra_name: str
    pada: int
    is_retrograde: bool
    dignity: DignityContext
    combustion: CombustionContext


class HouseContext(BaseModel):
    """One house with its lord and occupants."""

    model_config = ConfigDict(extra="forbid")

    house_number: int
    sign_index: int
    sign_name: str
    house_lord: str
    planets: list[str]


class ConjunctionContext(BaseModel):
    """A conjunction of two or more planets in one sign."""

    model_config = ConfigDict(extra="forbid")

    sign_index: int
    sign_name: str
    house_number: int
    planets: list[str]
    is_stellium: bool


class AspectContext(BaseModel):
    """A Vedic aspect from one planet to a house."""

    model_config = ConfigDict(extra="forbid")

    aspecting_planet: str
    aspect_type: str
    aspected_house: int
    aspected_sign_index: int
    aspected_sign_name: str
    aspected_planets: list[str]


class NatalChartContext(BaseModel):
    """Normalized D1 chart. Always present when the D1 is available."""

    model_config = ConfigDict(extra="forbid")

    ascendant: AscendantContext
    planets: dict[str, PlanetContext]
    houses: dict[int, HouseContext]
    conjunctions: list[ConjunctionContext]
    aspects: list[AspectContext]


# ---------------------------------------------------------------------------
# Active Dasha
# ---------------------------------------------------------------------------


class DashaPeriodContext(BaseModel):
    """One Dasha period, timezone-normalized.

    The API schema already returns aware datetimes; we preserve them
    as-is and re-serialize to ISO strings at the LLM boundary. Keeping
    datetime here (not str) lets tests assert tz-awareness.
    """

    model_config = ConfigDict(extra="forbid")

    lord: str
    start_date: datetime
    end_date: datetime
    duration_years: float
    is_balance: bool


class CurrentDashaContext(BaseModel):
    """Active Mahadasha / Antardasha / Pratyantardasha."""

    model_config = ConfigDict(extra="forbid")

    query_datetime: datetime
    mahadasha: DashaPeriodContext
    antardasha: DashaPeriodContext
    pratyantardasha: DashaPeriodContext


# ---------------------------------------------------------------------------
# Current transits
# ---------------------------------------------------------------------------


class TransitReportContext(BaseModel):
    """One graha's transit-vs-natal house comparison."""

    model_config = ConfigDict(extra="forbid")

    graha: str
    natal_house: int
    natal_sign_index: int
    transit_house: int
    transit_sign_index: int
    transit_sign_name: str
    transit_sign_lord: str
    house_lord: str


class CurrentTransitsContext(BaseModel):
    """All transit house reports at a target datetime.

    target_datetime arrives as a string from the API. We parse it to an
    aware datetime and also keep the original string for traceability.
    This is the asymmetry noted in the Phase 0 audit.
    """

    model_config = ConfigDict(extra="forbid")

    target_datetime: datetime
    raw_target_datetime: str
    natal_ascendant_sign_index: int
    reports: list[TransitReportContext]


# ---------------------------------------------------------------------------
# Data availability flags
# ---------------------------------------------------------------------------


class DataAvailability(BaseModel):
    """Which optional context blocks were populated for this request."""

    model_config = ConfigDict(extra="forbid")

    d1_available: bool = False
    d9_available: bool = False
    d10_available: bool = False
    dasha_available: bool = False
    transits_available: bool = False


# ---------------------------------------------------------------------------
# Top-level context
# ---------------------------------------------------------------------------

class ShadbalaContext(BaseModel):
    """Per-planet shadbala summary."""
    model_config = ConfigDict(extra="forbid")

    planets: dict[str, dict[str, float]]


class AvasthaContext(BaseModel):
    """Per-planet avastha summary."""
    model_config = ConfigDict(extra="forbid")

    planets: dict[str, dict]


class PlanetaryAnalysisContext(BaseModel):
    """Aggregated planetary analysis results from any of the analysis tools.

    All sub-fields are optional: a plan for `general_question` calls none
    of these tools, while `planet_analysis` calls shadbala and avastha.

    Only populated fields are emitted in data_used. Keys are the tool
    names, so a future reader knows which analysis produced which data.
    """
    model_config = ConfigDict(extra="forbid")

    shadbala: ShadbalaContext | None = None
    avastha: AvasthaContext | None = None
    vimsopaka_bala: dict | None = None
    bhavabala: dict | None = None


class ChartContext(BaseModel):
    """Structured context handed to the LLM orchestrator.

    data_used records which source blocks contributed, so the final
    response can report `data_used` to the frontend (Section 14).
    """

    model_config = ConfigDict(extra="forbid")

    calculation_metadata: CalculationMetadata
    natal_chart: NatalChartContext
    current_dasha: CurrentDashaContext | None = None
    current_transits: CurrentTransitsContext | None = None
    data_availability: DataAvailability
    data_used: list[str] = Field(default_factory=list)
    planetary_analysis: PlanetaryAnalysisContext | None = None
    # Compact extras read from the stored snapshot: yogas, doshas,
    # divisional charts (D9/D10), panchanga.
    extras: dict[str, dict] = Field(default_factory=dict)



# Convenience alias used in resolver output typing.
IntentName = Literal[
    "marriage_analysis",
    "career_analysis",
    "planet_analysis",
    "dasha_analysis",
    "yearly_forecast",
    "yoga_analysis",
    "transit_analysis",
    "general_question",
]