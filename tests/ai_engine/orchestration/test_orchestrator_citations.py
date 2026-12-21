"""Citations: only passages the answer cites are returned; stream errors."""

from __future__ import annotations

import json

import pytest

from app.ai_engine.context.context_builder import ContextBuilder
from app.ai_engine.orchestration.orchestrator import Orchestrator
from tests.ai_engine.tools.conftest import AUTH_USER, OWNED_PROFILE

PASSAGES = [
    {"id": 1, "title": "BPHS", "content": "Venus rules marriage.", "source": "b",
     "chapter": "18", "sloka": "3", "page": 160},
    {"id": 2, "title": "BPHS", "content": "Mars gives courage.", "source": "b",
     "chapter": "3", "sloka": "9", "page": 30},
]


class _Retriever:
    async def query_for_prompt(self, question):
        return [dict(p) for p in PASSAGES]


def _orch(llm, chart_service, dasha_service, transit_service, profile_service):
    return Orchestrator(
        llm=llm,
        context_builder=ContextBuilder(),
        chart_service=chart_service,
        dasha_service=dasha_service,
        transit_service=transit_service,
        profile_service=profile_service,
        retriever=_Retriever(),
    )


@pytest.mark.asyncio
async def test_only_cited_passages_are_returned(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "Venus matters for marriage [1]."
    res = await _orch(llm, chart_service, dasha_service, transit_service, profile_service).answer(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER, question="Explain Saturn in my chart",
    )
    assert [s["id"] for s in res.sources] == [1]
    # RAG was used even though only one passage is cited.
    assert "RETRIEVED_KNOWLEDGE" in res.data_used


@pytest.mark.asyncio
async def test_no_marker_means_no_sources(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "A general answer with no citation."
    res = await _orch(llm, chart_service, dasha_service, transit_service, profile_service).answer(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER, question="Explain Saturn in my chart",
    )
    assert res.sources == []


@pytest.mark.asyncio
async def test_invented_marker_is_ignored(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "See [7] and also [2]."
    res = await _orch(llm, chart_service, dasha_service, transit_service, profile_service).answer(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER, question="Explain Saturn in my chart",
    )
    assert [s["id"] for s in res.sources] == [2]


@pytest.mark.asyncio
async def test_stream_done_event_carries_cited_sources_and_message_id(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    llm.response_text = "Mars is about courage [2]."
    orch = _orch(llm, chart_service, dasha_service, transit_service, profile_service)
    events = []
    async for chunk in orch.answer_stream(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER, question="Explain Mars in my chart",
    ):
        for line in chunk.splitlines():
            if line.startswith("data: ") and line != "data: [DONE]":
                events.append(json.loads(line[6:]))
    start, done = events[0], events[-1]
    assert done["type"] == "done"
    assert [s["id"] for s in done["sources"]] == [2]
    assert done["message_id"] == start["message_id"]


@pytest.mark.asyncio
async def test_mid_stream_failure_emits_error_event_not_exception(
    llm, chart_service, dasha_service, transit_service, profile_service
):
    from app.ai_engine.exceptions import LLMTimeoutError

    async def _boom(*, messages, temperature=None, max_tokens=None):
        yield "partial "
        raise LLMTimeoutError("timed out")

    llm.generate_stream = _boom
    orch = _orch(llm, chart_service, dasha_service, transit_service, profile_service)
    lines = []
    async for chunk in orch.answer_stream(
        profile_id=OWNED_PROFILE, user_id=AUTH_USER, question="Explain Mars in my chart",
    ):
        lines.extend(l for l in chunk.splitlines() if l)
    payloads = [json.loads(l[6:]) for l in lines if l.startswith("data: {")]
    assert payloads[-1]["type"] == "error"
    assert payloads[-1]["code"] == "LLM_TIMEOUT"
    assert not any(p["type"] == "done" for p in payloads)
    assert lines[-1] == "data: [DONE]"
