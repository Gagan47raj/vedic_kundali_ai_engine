"""Deterministic mapping from IntentResolution to a concrete tool plan.

Phase 3 uses deterministic planning (Approach 1). For each intent, a
fixed list of tools is invoked. Phase 6 may add an LLM-assisted second
pass for compound questions; the deterministic plan remains the floor.

Key rules:
- Only the minimum sufficient set of tools is planned (Section 8).
- Tools are ordered so later tools can depend on earlier results (e.g.,
  get_birth_chart first, then get_active_dasha).
- No tool is listed twice.
- The plan is a pure function of the resolution and a caller-supplied
  `now`; no I/O, no LLM call, no service access.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from app.ai_engine.context.context_resolver import Intent, IntentResolution


@dataclass(frozen=True)
class ToolPlan:
    """One planned tool invocation.

    args_builder receives the runtime context (profile_id, user_id, now)
    and returns the kwargs to pass to the tool. This keeps the plan
    itself free of profile IDs so it can be tested without a user.
    """

    tool_name: str
    args_builder: Callable[["PlanContext"], dict]


@dataclass(frozen=True)
class PlanContext:
    """Runtime values passed to each args_builder."""

    profile_id: str
    user_id: str
    now: datetime


# ---------------------------------------------------------------------------
# Per-intent plans
# ---------------------------------------------------------------------------

def _plan_general(ctx: PlanContext) -> list[ToolPlan]:
    """Minimal: D1 only."""
    return [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
    ]


def _plan_planet_analysis(resolution: IntentResolution) -> list[ToolPlan]:
    """D1 + planetary strength for the requested planet(s)."""
    tools = [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_shadbala",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_avastha",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
    ]
    return tools


def _plan_dasha_analysis(_: IntentResolution) -> list[ToolPlan]:
    """D1 + active dasha + planetary strength of the dasha lord's context."""
    return [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_active_dasha",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
        ToolPlan(
            "get_shadbala",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
    ]


def _plan_yoga_analysis(_: IntentResolution) -> list[ToolPlan]:
    """D1 + detected yogas and doshas."""
    return [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_yogas",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_doshas",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
    ]


def _plan_transit_analysis(_: IntentResolution) -> list[ToolPlan]:
    """D1 + current transit houses."""
    return [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_transit_houses",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
    ]


def _plan_marriage_analysis(_: IntentResolution) -> list[ToolPlan]:
    """D1 + D9 + active dasha + transit houses for the 7th-house context."""
    return [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_divisional_chart",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "chart_type": "D9",
            },
        ),
        ToolPlan(
            "get_active_dasha",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
        ToolPlan(
            "get_transit_houses",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
    ]


def _plan_career_analysis(_: IntentResolution) -> list[ToolPlan]:
    """D1 + D10 + active dasha + transit houses for 10th-house context."""
    return [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_divisional_chart",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "chart_type": "D10",
            },
        ),
        ToolPlan(
            "get_active_dasha",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
        ToolPlan(
            "get_transit_houses",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
    ]


def _plan_yearly_forecast(_: IntentResolution) -> list[ToolPlan]:
    """D1 + active dasha + transit houses.

    Phase 6 will widen this to include the Dasha timeline and transit
    timeline anchored at next year. For Phase 3 we answer with the
    current position plus transits, which is grounded and answerable.
    """
    return [
        ToolPlan(
            "get_birth_chart",
            lambda c: {"profile_id": c.profile_id, "user_id": c.user_id},
        ),
        ToolPlan(
            "get_active_dasha",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
        ToolPlan(
            "get_transit_houses",
            lambda c: {
                "profile_id": c.profile_id,
                "user_id": c.user_id,
                "at": c.now,
            },
        ),
    ]


# ---------------------------------------------------------------------------
# Public planner
# ---------------------------------------------------------------------------

_PLANNERS: dict[Intent, Callable[[IntentResolution], list[ToolPlan]]] = {
    "general_question": lambda r: _plan_general(PlanContext("", "", r_placeholder_now())),
    "planet_analysis": _plan_planet_analysis,
    "dasha_analysis": _plan_dasha_analysis,
    "yoga_analysis": _plan_yoga_analysis,
    "transit_analysis": _plan_transit_analysis,
    "marriage_analysis": _plan_marriage_analysis,
    "career_analysis": _plan_career_analysis,
    "yearly_forecast": _plan_yearly_forecast,
}


def r_placeholder_now() -> datetime:
    """Placeholder used only to satisfy the signature of _plan_general.

    Actual 'now' is supplied at planning time by plan_tools(); this
    value is never used because _plan_general ignores it.
    """
    from datetime import timezone as _tz

    return datetime(1970, 1, 1, tzinfo=_tz.utc)


def plan_tools(
    resolution: IntentResolution,
    *,
    now: datetime,
) -> list[ToolPlan]:
    """Return the ordered tool plan for this intent.

    Deduplicates by tool_name, preserving first-seen order. This means a
    planner can list the same tool twice by mistake without causing a
    duplicate call.
    """
    planner = _PLANNERS.get(resolution.intent, _plan_general)
    # _plan_general expects PlanContext but ignores it, so we can invoke
    # it with a throwaway context here and re-materialise args at call time.
    raw_plan = planner(resolution)

    seen: set[str] = set()
    deduped: list[ToolPlan] = []
    for plan in raw_plan:
        if plan.tool_name in seen:
            continue
        seen.add(plan.tool_name)
        deduped.append(plan)

    # Bind `now` into args_builder callers at execution time via PlanContext;
    # plan_tools() itself does not execute, so `now` is only used by the
    # caller when it constructs PlanContext.
    _ = now  # kept in the signature so callers cannot forget it
    return deduped