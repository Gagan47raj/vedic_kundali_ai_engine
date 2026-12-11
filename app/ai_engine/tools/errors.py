"""Translation helpers from service-layer failures to AIEngineError.

The services signal cross-tenant access in two ways:
  - Most methods return None.
  - CompatibilityService raises ValueError with 'profile not found'.

These helpers give every tool one consistent way to translate.
"""

from __future__ import annotations

from app.ai_engine.exceptions import (
    AstrologyServiceError,
    MissingChartDataError,
    UnauthorizedProfileError,
)


def require_profile(result, *, profile_id: str):
    """Raise UnauthorizedProfileError if the service returned None.

    Used by tools whose service returns None only for missing/unowned
    profiles. Tools whose None can also mean 'out of range' must call
    the appropriate helper instead (see require_dasha_at).
    """
    if result is None:
        raise UnauthorizedProfileError(
            f"Profile not found or not accessible: {profile_id}"
        )
    return result


def require_dasha_at(result, *, profile_id: str, at):
    """Translate a None from get_active_dasha to the correct error.

    get_active_dasha returns None both when the profile is missing and
    when `at` is outside the Dasha tree. Callers must first confirm the
    profile exists; if it does, None means the date is out of range.
    """
    if result is None:
        raise MissingChartDataError(
            f"No Dasha period active for profile {profile_id} at {at.isoformat()}."
        )
    return result


def wrap_compatibility(call, *, profile_id: str):
    """CompatibilityService raises ValueError('... profile not found').

    Wrap so the caller sees UnauthorizedProfileError, and any other
    ValueError becomes AstrologyServiceError.
    """
    try:
        return call()
    except ValueError as exc:
        message = str(exc).lower()
        if "not found" in message:
            raise UnauthorizedProfileError(
                f"Compatibility partner not found or not accessible: {profile_id}"
            ) from exc
        raise AstrologyServiceError(
            f"Compatibility calculation failed: {exc}"
        ) from exc