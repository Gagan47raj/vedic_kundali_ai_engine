from __future__ import annotations

import pytest

from app.ai_engine.exceptions import AIEngineError, AstrologyServiceError
from app.ai_engine.tools.tool_registry import get_tool_registry


def test_registry_lists_all_tools():
    reg = get_tool_registry()
    for name in (
        "get_birth_chart",
        "get_divisional_chart",
        "get_active_dasha",
        "get_dasha_timeline",
        "get_transit_houses",
        "get_transit_timeline",
        "get_shadbala",
        "get_yogas",
        "get_doshas",
        "get_compatibility_report",
    ):
        assert name in reg.names


@pytest.mark.asyncio
async def test_registry_unknown_tool():
    reg = get_tool_registry()
    with pytest.raises(AstrologyServiceError):
        await reg.call("nonexistent")


@pytest.mark.asyncio
async def test_registry_records_invocation(monkeypatch):
    """Register a trivial async function and confirm the record is kept."""
    reg = get_tool_registry()

    async def fake():
        return 42

    # Bypass the strict registration API by mutating the internal map
    # for this test only; this is a test harness, not production code.
    reg._tools["fake"] = fake
    assert await reg.call("fake") == 42
    assert len(reg.records) == 1
    assert reg.records[0].tool_name == "fake"
    assert reg.records[0].succeeded is True


@pytest.mark.asyncio
async def test_registry_call_budget():
    """Once the budget is hit, further calls fail fast."""
    reg = get_tool_registry()

    async def fake():
        return None

    reg._tools["fake"] = fake
    for _ in range(reg._max_calls):
        await reg.call("fake")
    with pytest.raises(AIEngineError):
        await reg.call("fake")