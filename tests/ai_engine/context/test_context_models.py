"""Sanity tests for context Pydantic models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.ai_engine.context.context_models import (
    CalculationMetadata,
    DataAvailability,
    PlanetContext,
)
from datetime import datetime, timezone


def test_calculation_metadata_rejects_extra_fields():
    with pytest.raises(ValidationError):
        CalculationMetadata(
            generated_at=datetime.now(timezone.utc),
            timezone="Asia/Kolkata",
            ayanamsa="LAHIRI",
            house_system="WHOLE_SIGN",
            zodiac="SIDEREAL",
            node_type="mean",
            unexpected="oops",  # extra="forbid"
        )


def test_data_availability_defaults_false():
    d = DataAvailability()
    assert d.d1_available is False
    assert d.dasha_available is False
    assert d.transits_available is False


def test_planet_context_requires_dignity_and_combustion():
    with pytest.raises(ValidationError):
        PlanetContext(
            graha="SUN",
            sign_index=7,
            sign_name="Scorpio",
            degree_in_sign=0.07,
            house_number=5,
            nakshatra_name="Vishakha",
            pada=4,
            is_retrograde=False,
            # dignity and combustion missing
        )