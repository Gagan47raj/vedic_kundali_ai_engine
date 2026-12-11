from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.ai_engine.exceptions import (
    MissingChartDataError,
    UnauthorizedProfileError,
)
from app.ai_engine.tools.dasha_tools import get_active_dasha
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OWNED_PROFILE,
    OTHER_USER,
)


@pytest.mark.asyncio
async def test_active_dasha_owner(dasha_service, profile_service):
    result = await get_active_dasha(
        dasha_service=dasha_service,
        profile_service=profile_service,
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        at=datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc),
    )
    assert result.mahadasha.lord == "JUPITER"


@pytest.mark.asyncio
async def test_active_dasha_other_user_forbidden(dasha_service, profile_service):
    with pytest.raises(UnauthorizedProfileError):
        await get_active_dasha(
            dasha_service=dasha_service,
            profile_service=profile_service,
            profile_id=OWNED_PROFILE,
            user_id=OTHER_USER,
            at=datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc),
        )


@pytest.mark.asyncio
async def test_active_dasha_out_of_range_is_missing_data(
    dasha_service, profile_service
):
    """The profile exists but the date is outside the tree -> 422, not 404."""
    with pytest.raises(MissingChartDataError):
        await get_active_dasha(
            dasha_service=dasha_service,
            profile_service=profile_service,
            profile_id=OWNED_PROFILE,
            user_id=AUTH_USER,
            at=datetime(1990, 1, 1, tzinfo=timezone.utc),
        )