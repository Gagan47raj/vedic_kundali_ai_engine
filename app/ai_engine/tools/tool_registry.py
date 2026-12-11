"""Registry of read-only astrology tools.

Provides:
- A name -> callable map for the orchestrator (Phase 3).
- A per-request call budget.
- A structured ToolCallRecord for observability (Section 16).

The registry does not construct services. Callers inject them via the
registered function's keyword arguments. This keeps ownership handling
in the FastAPI dependency graph where it already lives.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine

from app.ai_engine.config import get_ai_settings
from app.ai_engine.exceptions import AIEngineError, AstrologyServiceError


@dataclass(frozen=True)
class ToolCallRecord:
    """Structured record of one tool invocation for observability."""

    tool_name: str
    started_at: datetime
    duration_ms: float
    succeeded: bool
    error_code: str | None = None


ToolFn = Callable[..., Coroutine[Any, Any, Any]]


@dataclass
class ToolRegistry:
    """Name -> tool callable, plus a call budget per request."""

    _tools: dict[str, ToolFn] = field(default_factory=dict)
    _max_calls: int = 0
    _calls_made: int = 0
    _records: list[ToolCallRecord] = field(default_factory=list)

    @classmethod
    def build(cls) -> "ToolRegistry":
        from app.ai_engine.tools import (
            chart_tools,
            compatibility_tools,
            dasha_tools,
            planetary_tools,
            transit_tools,
            yoga_tools,
        )

        registry = cls()
        registry._max_calls = get_ai_settings().ai_max_tool_calls_per_request
        registry._register("get_birth_chart", chart_tools.get_birth_chart)
        registry._register(
            "get_divisional_chart", chart_tools.get_divisional_chart
        )
        registry._register("get_active_dasha", dasha_tools.get_active_dasha)
        registry._register(
            "get_dasha_timeline", dasha_tools.get_dasha_timeline
        )
        registry._register(
            "get_transit_houses", transit_tools.get_transit_houses
        )
        registry._register(
            "get_transit_timeline", transit_tools.get_transit_timeline
        )
        registry._register("get_shadbala", planetary_tools.get_shadbala)
        registry._register("get_bhavabala", planetary_tools.get_bhavabala)
        registry._register(
            "get_vimsopaka_bala", planetary_tools.get_vimsopaka_bala
        )
        registry._register("get_avastha", planetary_tools.get_avastha)
        registry._register("get_panchanga", planetary_tools.get_panchanga)
        registry._register(
            "get_ashtakavarga", planetary_tools.get_ashtakavarga
        )
        registry._register("get_yogas", yoga_tools.get_yogas)
        registry._register("get_doshas", yoga_tools.get_doshas)
        registry._register(
            "get_compatibility_report",
            compatibility_tools.get_compatibility_report,
        )
        return registry

    def _register(self, name: str, fn: ToolFn) -> None:
        if name in self._tools:
            raise RuntimeError(f"Duplicate tool registration: {name}")
        self._tools[name] = fn

    @property
    def names(self) -> list[str]:
        return sorted(self._tools)

    @property
    def calls_made(self) -> int:
        return self._calls_made

    @property
    def records(self) -> list[ToolCallRecord]:
        return list(self._records)

    async def call(self, name: str, **kwargs: Any) -> Any:
        """Invoke a tool by name, enforcing the call budget.

        Errors from the tool are propagated unchanged so the orchestrator
        can decide whether to retry, fall back, or fail.
        """
        if name not in self._tools:
            raise AstrologyServiceError(f"Unknown tool: {name}")
        if self._calls_made >= self._max_calls:
            raise AIEngineError(
                f"Tool call budget exceeded ({self._max_calls} per request)."
            )

        self._calls_made += 1
        started = datetime.now(timezone.utc)
        try:
            result = await self._tools[name](**kwargs)
        except AIEngineError as exc:
            self._record(name, started, success=False, code=exc.error_code)
            raise
        except Exception as exc:  # noqa: BLE001 - translate then re-raise
            self._record(name, started, success=False, code="unexpected")
            raise AstrologyServiceError(
                f"Tool {name!r} raised unexpectedly: {exc}"
            ) from exc
        self._record(name, started, success=True, code=None)
        return result

    def _record(
        self,
        name: str,
        started: datetime,
        *,
        success: bool,
        code: str | None,
    ) -> None:
        ended = datetime.now(timezone.utc)
        self._records.append(
            ToolCallRecord(
                tool_name=name,
                started_at=started,
                duration_ms=(ended - started).total_seconds() * 1000.0,
                succeeded=success,
                error_code=code,
            )
        )


def get_tool_registry() -> ToolRegistry:
    """Factory for a per-request registry instance.

    Not cached: each request needs its own call budget and records.
    """
    return ToolRegistry.build()