"""Fixtures for prompt tests."""

from __future__ import annotations

import pytest

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.context.context_models import ChartContext
from tests.ai_engine.context._fixtures import (
    make_sample_active_dasha,
    make_sample_d1,
    make_sample_transit_houses,
)


@pytest.fixture
def full_context() -> ChartContext:
    return ContextBuilder().build(
        profile_timezone="Asia/Kolkata",
        d1=make_sample_d1(),
        active_dasha=make_sample_active_dasha(),
        transit_houses=make_sample_transit_houses(),
    )