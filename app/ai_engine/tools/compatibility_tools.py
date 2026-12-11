"""Compatibility tool.

The AI tool deliberately accepts only `other_profile_id`, never raw
birth data. The 'self' side is always the authenticated user's own
profile, resolved server-side. This prevents an LLM from being coaxed
into probing arbitrary third-party birth data.
"""

from __future__ import annotations

from app.ai_engine.exceptions import (
    AstrologyServiceError,
    UnauthorizedProfileError,
)
from app.ai_engine.tools.errors import require_profile, wrap_compatibility
from app.schemas.compatibility import CompatibilityReportResponse
from app.services.compatibility_service import CompatibilityService
from app.services.profile_service import ProfileService


async def get_compatibility_report(
    *,
    compatibility_service: CompatibilityService,
    profile_service: ProfileService,
    profile_id: str,
    user_id: str,
    other_profile_id: str,
) -> CompatibilityReportResponse:
    """Full compatibility between the caller's profile and another.

    Both profiles must belong to the authenticated user (the existing
    service already enforces this via ProfileService.get_profile).
    """
    if other_profile_id == profile_id:
        raise UnauthorizedProfileError(
            "Cannot compute compatibility of a profile with itself."
        )

    # Confirm both profiles exist and are owned before calling the
    # report. This converts the service's ValueError into the same
    # 404 shape as every other tool.
    self_profile = await profile_service.get_profile(
        profile_id=profile_id, user_id=user_id
    )
    require_profile(self_profile, profile_id=profile_id)
    other_profile = await profile_service.get_profile(
        profile_id=other_profile_id, user_id=user_id
    )
    require_profile(other_profile, profile_id=other_profile_id)

    from app.schemas.compatibility import AshtakootaRequest

    request = AshtakootaRequest(
        bride_profile_id=profile_id,
        groom_profile_id=other_profile_id,
    )
    try:
        return await compatibility_service.get_full_report(
            user_id=user_id, request=request
        )
    except ValueError as exc:
        # Defensive: already validated both profiles, but guard against
        # any other ValueError the report computation may raise.
        raise AstrologyServiceError(
            f"Compatibility report failed: {exc}"
        ) from exc