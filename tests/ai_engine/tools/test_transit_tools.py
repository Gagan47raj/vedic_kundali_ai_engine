from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.ai_engine.exceptions import UnauthorizedProfileError
from app.ai_engine.tools.transit_tools import get_transit_houses
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OWNED_PROFILE,
    OTHER_USER,
)


@pytest.mark.asyncio
async def test_transit_houses_owner(transit_service):
    result = await get_transit_houses(
        transit_service=transit_service,
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        at=datetime(2026, 12, 11, 3, 30, tzinfo=timezone.utc),
    )
    assert result.natal_ascendant_sign_index == 3


@pytest.mark.asyncio
async def test_transit_houses_other_user_forbidden(transit_service):
    with pytest.raises(UnauthorizedProfileError):
        await get_transit_houses(
            transit_service=transit_service,
            profile_id=OWNED_PROFILE,
            user_id=OTHER_USER,
            at=datetime(2026, 12, 11, 3, 30, tzinfo=timezone.utc),
        )