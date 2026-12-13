"""Chart tools: D1 and divisional charts."""

from __future__ import annotations

from app.ai_engine.exceptions import (
    AstrologyServiceError,
    MissingChartDataError,
)
from app.ai_engine.tools.errors import require_profile
from app.schemas.chart import D1ChartResponse
from app.schemas.divisional import DivisionalChartResponse
from app.services.chart_service import ChartService


SUPPORTED_DIVISIONAL_TYPES: frozenset[str] = frozenset({
    "D2", "D3", "D4", "D7", "D9", "D10", "D12",
    "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60",
})


async def get_birth_chart(
    *,
    chart_service: ChartService,
    profile_id: str,
    user_id: str,
) -> D1ChartResponse:
    """Return the D1 chart for the authenticated user's profile."""
    result = await chart_service.get_d1_chart(
        profile_id=profile_id, user_id=user_id
    )
    return require_profile(result, profile_id=profile_id)


async def get_divisional_chart(
    *,
    chart_service: ChartService,
    profile_id: str,
    user_id: str,
    chart_type: str,
) -> DivisionalChartResponse:
    """Return a divisional chart.

    Validates chart_type before calling the service so that a bad LLM
    argument fails as an argument error, not as a profile error.
    """
    normalized = chart_type.strip().upper()
    if normalized not in SUPPORTED_DIVISIONAL_TYPES:
        raise MissingChartDataError(
            f"Unsupported divisional chart type: {chart_type!r}. "
            f"Supported: {sorted(SUPPORTED_DIVISIONAL_TYPES)}"
        )
    try:
        result = await chart_service.get_divisional_chart(
            profile_id=profile_id, user_id=user_id, chart_type=normalized.lower()
        )
    except ValueError as exc:
        # get_builder returned None for an unsupported type. Should not
        # happen because we pre-validated, but defend anyway.
        raise AstrologyServiceError(
            f"Divisional chart calculation failed: {exc}"
        ) from exc
    return require_profile(result, profile_id=profile_id)