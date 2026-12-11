"""Read-only astrology tools exposed to the AI orchestrator.

Each tool is a thin adapter over an existing service method. Tools never
construct services, never touch MongoDB directly, and never calculate.
Ownership is enforced by the underlying service (returns None or raises
ValueError for cross-tenant access); tools translate that into the
appropriate AIEngineError.
"""

from app.ai_engine.tools.tool_registry import (
    ToolCallRecord,
    ToolRegistry,
    get_tool_registry,
)

__all__ = ["ToolRegistry", "ToolCallRecord", "get_tool_registry"]