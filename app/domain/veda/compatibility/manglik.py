"""Manglik compatibility — pair analysis of Manglik Dosha.

Determines whether a bride-groom pair has compatible Manglik status.

Rules:
- Both non-Manglik: Excellent.
- Both Manglik: Good (Doshas cancel).
- One Manglik, one non-Manglik: Challenging (requires remedies).
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.compatibility.types import CompatibilityProfile
from app.domain.veda.doshas.manglik_dosha import detect_manglik_dosha


@dataclass(frozen=True)
class ManglikStatus:
    """Manglik status for one profile.

    is_manglik: whether the profile has Manglik Dosha (not cancelled).
    severity: severity level (Strong, Moderate, Mild, Cancelled, None).
    house: the house of Mars if Manglik, else None.
    description: human-readable description.
    """
    is_manglik: bool
    severity: str
    house: int | None
    description: str


@dataclass(frozen=True)
class ManglikPairResult:
    """Manglik compatibility for a pair.

    bride_status: bride's Manglik status.
    groom_status: groom's Manglik status.
    compatibility: "Excellent", "Good", or "Challenging".
    recommendation: human-readable recommendation.
    """
    bride_status: ManglikStatus
    groom_status: ManglikStatus
    compatibility: str
    recommendation: str


def _get_manglik_status(
    profile: CompatibilityProfile,
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> ManglikStatus:
    """Get Manglik status for a profile."""
    doshas = detect_manglik_dosha(natal_positions, ascendant)

    if not doshas:
        return ManglikStatus(
            is_manglik=False,
            severity="None",
            house=None,
            description="No Manglik Dosha",
        )

    dosha = doshas[0]
    house = dosha.houses[0] if dosha.houses else None
    is_manglik = dosha.severity != "Cancelled"

    return ManglikStatus(
        is_manglik=is_manglik,
        severity=dosha.severity,
        house=house,
        description=dosha.description,
    )


def compute_manglik_pair(
    bride: CompatibilityProfile,
    groom: CompatibilityProfile,
    bride_positions: dict[Graha, PlanetPosition],
    groom_positions: dict[Graha, PlanetPosition],
    bride_ascendant: AscendantResult,
    groom_ascendant: AscendantResult,
) -> ManglikPairResult:
    """Compute Manglik compatibility for a pair.

    Args:
        bride: bride's compatibility profile.
        groom: groom's compatibility profile.
        bride_positions: bride's natal positions.
        groom_positions: groom's natal positions.
        bride_ascendant: bride's Ascendant.
        groom_ascendant: groom's Ascendant.

    Returns:
        ManglikPairResult with individual statuses and compatibility.
    """
    bride_status = _get_manglik_status(
        bride, bride_positions, bride_ascendant
    )
    groom_status = _get_manglik_status(
        groom, groom_positions, groom_ascendant
    )

    if not bride_status.is_manglik and not groom_status.is_manglik:
        compatibility = "Excellent"
        recommendation = (
            "Neither partner has Manglik Dosha. No Manglik-related "
            "compatibility concerns."
        )
    elif bride_status.is_manglik and groom_status.is_manglik:
        compatibility = "Good"
        recommendation = (
            "Both partners have Manglik Dosha. The Doshas cancel "
            "each other, which is considered auspicious."
        )
    else:
        compatibility = "Challenging"
        manglik_side = "bride" if bride_status.is_manglik else "groom"
        recommendation = (
            f"Only the {manglik_side} has Manglik Dosha. This is "
            f"traditionally considered challenging for marriage. "
            f"Remedies (e.g., Kumbh Vivah, Mangal Shanti Puja) are "
            f"recommended before proceeding."
        )

    return ManglikPairResult(
        bride_status=bride_status,
        groom_status=groom_status,
        compatibility=compatibility,
        recommendation=recommendation,
    )