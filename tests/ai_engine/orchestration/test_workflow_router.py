"""Workflow router tests: plan shape per intent."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.ai_engine.context.context_resolver import resolve_intent
from app.ai_engine.orchestration.workflow_router import (
    PlanContext,
    plan_tools,
)


FIXED_NOW = datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)


def _tool_names(question: str) -> list[str]:
    resolution = resolve_intent(question)
    plan = plan_tools(resolution, now=FIXED_NOW)
    return [p.tool_name for p in plan]


def test_general_question_plans_only_d1():
    assert _tool_names("Tell me about my chart") == ["get_birth_chart"]


def test_planet_analysis_includes_strength():
    names = _tool_names("Explain Saturn in my chart")
    assert names[0] == "get_birth_chart"
    assert "get_shadbala" in names
    assert "get_avastha" in names
    # Should not over-fetch dasha/transits.
    assert "get_active_dasha" not in names
    assert "get_transit_houses" not in names


def test_dasha_analysis_includes_active_dasha():
    names = _tool_names("What is happening in my current Mahadasha?")
    assert "get_birth_chart" in names
    assert "get_active_dasha" in names
    assert "get_transit_houses" not in names


def test_yoga_analysis_includes_yogas_and_doshas():
    names = _tool_names("Do I have Raj Yoga?")
    assert "get_birth_chart" in names
    assert "get_yogas" in names
    assert "get_doshas" in names


def test_transit_analysis_includes_transit_houses():
    names = _tool_names("What are my current transits?")
    assert "get_birth_chart" in names
    assert "get_transit_houses" in names
    assert "get_active_dasha" not in names


def test_marriage_includes_d9_and_transits():
    names = _tool_names("When will I get married?")
    assert "get_birth_chart" in names
    assert "get_divisional_chart" in names
    assert "get_active_dasha" in names
    assert "get_transit_houses" in names


def test_career_includes_d10_and_not_d9():
    names = _tool_names("How will my career be?")
    assert "get_divisional_chart" in names
    assert "get_active_dasha" in names
    assert "get_transit_houses" in names
    # D9 must not be planned for career.
    # (We cannot distinguish D9 vs D10 from tool names alone here; the
    # arg builder's chart_type is inspected in the dedicated test below.)


def test_divisional_chart_type_is_d9_for_marriage():
    resolution = resolve_intent("When will I get married?")
    plan = plan_tools(resolution, now=FIXED_NOW)
    ctx = PlanContext(
        profile_id="prof_x", user_id="user_x", now=FIXED_NOW
    )
    div = next(p for p in plan if p.tool_name == "get_divisional_chart")
    assert div.args_builder(ctx)["chart_type"] == "D9"


def test_divisional_chart_type_is_d10_for_career():
    resolution = resolve_intent("How will my career be?")
    plan = plan_tools(resolution, now=FIXED_NOW)
    ctx = PlanContext(
        profile_id="prof_x", user_id="user_x", now=FIXED_NOW
    )
    div = next(p for p in plan if p.tool_name == "get_divisional_chart")
    assert div.args_builder(ctx)["chart_type"] == "D10"


def test_no_duplicate_tools_in_any_plan():
    for question in (
        "Tell me about my chart",
        "Explain Saturn in my chart",
        "What is happening in my current Mahadasha?",
        "Do I have Raj Yoga?",
        "What are my current transits?",
        "When will I get married?",
        "How will my career be?",
        "What should I expect next year?",
    ):
        names = _tool_names(question)
        assert len(names) == len(set(names)), (
            f"Duplicate tools for {question!r}: {names}"
        )


def test_now_is_propagated_into_dasha_and_transit_plans():
    resolution = resolve_intent("What is happening in my current Mahadasha?")
    plan = plan_tools(resolution, now=FIXED_NOW)
    ctx = PlanContext(
        profile_id="p", user_id="u", now=FIXED_NOW
    )
    for p in plan:
        kwargs = p.args_builder(ctx)
        if p.tool_name in ("get_active_dasha", "get_transit_houses"):
            assert kwargs["at"] == FIXED_NOW