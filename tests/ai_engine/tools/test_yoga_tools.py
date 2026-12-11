from __future__ import annotations

import pytest

from app.ai_engine.exceptions import UnauthorizedProfileError
from app.ai_engine.tools.yoga_tools import get_doshas, get_yogas
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OWNED_PROFILE,
    OTHER_USER,
)


@pytest.mark.asyncio
async def test_get_yogas_owner(chart_service):
    result = await get_yogas(
        chart_service=chart_service,
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
    )
    assert result.total == 0


@pytest.mark.asyncio
async def test_get_doshas_other_user_forbidden(chart_service):
    with pytest.raises(UnauthorizedProfileError):
        await get_doshas(
            chart_service=chart_service,
            profile_id=OWNED_PROFILE,
            user_id=OTHER_USER,
        )