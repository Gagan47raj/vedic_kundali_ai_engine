"""Orchestrator streaming tests."""

from __future__ import annotations

import json

import pytest

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.orchestration.orchestrator import Orchestrator
from tests.ai_engine.orchestration.conftest import MockLLMProvider
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OTHER_USER,
    OWNED_PROFILE,
)


def _build(llm, chart_service, dasha_service, transit_service, profile_service):
    return Orchestrator(
        llm=llm,
        context_builder=ContextBuilder(),
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
    )


def _parse_sse(line: str) -> dict | str:
    assert line.startswith("data: ")
    payload = line[len("data: "):].strip()
    if payload == "[DONE]":
        return "[DONE]"
    return json.loads(payload)


@pytest.mark.asyncio
async def test_answer_stream_yields_start_deltas_done(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "one two three"
    orch = _build(llm, chart_service, dasha_service, transit_service, profile_service)
    lines = []
    async for chunk in orch.answer_stream(
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        question="Tell me about my chart",
    ):
        for line in chunk.splitlines():
            if line:
                lines.append(line)

    events = [_parse_sse(l) for l in lines]
    assert events[0]["type"] == "start"
    assert events[-1] == "[DONE]"
    assert events[-2]["type"] == "done"
    deltas = [e["content"] for e in events if isinstance(e, dict) and e["type"] == "delta"]
    assert "".join(deltas).strip() == "one two three"


@pytest.mark.asyncio
async def test_answer_stream_cross_user_forbidden(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    orch = _build(llm, chart_service, dasha_service, transit_service, profile_service)
    from app.ai_engine.exceptions import UnauthorizedProfileError
    with pytest.raises(UnauthorizedProfileError):
        async for _ in orch.answer_stream(
            profile_id=OWNED_PROFILE,
            user_id=OTHER_USER,
            question="hi",
        ):
            pass
    assert llm.calls == []

