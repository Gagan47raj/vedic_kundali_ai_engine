from __future__ import annotations

import pytest

from app.ai_engine.exceptions import UnauthorizedProfileError
from app.ai_engine.tools.compatibility_tools import get_compatibility_report
from tests.ai_engine.tools.conftest import (
    AUTH_USER,
    OWNED_PROFILE,
    OTHER_PROFILE,
    OTHER_USER,
)


@pytest.mark.asyncio
async def test_compatibility_owner(compatibility_service, profile_service):
    result = await get_compatibility_report(
        compatibility_service=compatibility_service,
        profile_service=profile_service,
        profile_id=OWNED_PROFILE,
        user_id=AUTH_USER,
        other_profile_id=OTHER_PROFILE,
    )
    assert result.overall_verdict == "ok"


@pytest.mark.asyncio
async def test_compatibility_self_rejected(compatibility_service, profile_service):
    with pytest.raises(UnauthorizedProfileError):
        await get_compatibility_report(
            compatibility_service=compatibility_service,
            profile_service=profile_service,
            profile_id=OWNED_PROFILE,
            user_id=AUTH_USER,
            other_profile_id=OWNED_PROFILE,
        )


@pytest.mark.asyncio
async def test_compatibility_other_user_partner_forbidden(
    compatibility_service, profile_service
):
    with pytest.raises(UnauthorizedProfileError):
        await get_compatibility_report(
            compatibility_service=compatibility_service,
            profile_service=profile_service,
            profile_id=OWNED_PROFILE,
            user_id=OTHER_USER,
            other_profile_id=OTHER_PROFILE,
        )