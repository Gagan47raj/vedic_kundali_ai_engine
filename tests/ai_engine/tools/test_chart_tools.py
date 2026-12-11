from __future__ import annotations

import pytest

from app.ai_engine.exceptions import (
    MissingChartDataError,
    UnauthorizedProfileError,
)
from app.ai_engine.tools.chart_tools import (
    get_birth_chart,
    get_divisional_chart,
)
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OWNED_PROFILE,
    OTHER_USER,
)


@pytest.mark.asyncio
async def test_get_birth_chart_owner(chart_service):
    result = await get_birth_chart(
        chart_service=chart_service,
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
    )
    assert result.profile_id == "prof_test"  # fixture's D1


@pytest.mark.asyncio
async def test_get_birth_chart_other_user_forbidden(chart_service):
    with pytest.raises(UnauthorizedProfileError):
        await get_birth_chart(
            chart_service=chart_service,
            profile_id=OWNED_PROFILE,
            user_id=OTHER_USER,
        )


@pytest.mark.asyncio
async def test_divisional_chart_supported_type(chart_service):
    result = await get_divisional_chart(
        chart_service=chart_service,
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        chart_type="d9",
    )
    assert result.chart_type == "D9"
    assert chart_service.divisional_calls == ["D9"]


@pytest.mark.asyncio
async def test_divisional_chart_unsupported_type_rejected_before_service(
    chart_service,
):
    with pytest.raises(MissingChartDataError):
        await get_divisional_chart(
            chart_service=chart_service,
            profile_id=OWNED_PROFILE,
            user_id=AUTH_USER,
            chart_type="D99",
        )
    # Service must not have been called.
    assert chart_service.divisional_calls == []