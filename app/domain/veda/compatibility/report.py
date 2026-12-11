"""Full compatibility report — combines Ashtakoota and Manglik.

Orchestrates Phase 9.1 (Ashtakoota) and Phase 9.2 (Manglik) into
a single structured report with an overall verdict and recommendations.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.compatibility.ashtakoota import compute_ashtakoota
from app.domain.veda.compatibility.manglik import (
    ManglikPairResult,
    compute_manglik_pair,
)
from app.domain.veda.compatibility.types import (
    AshtakootaResult,
    CompatibilityProfile,
)


@dataclass(frozen=True)
class CompatibilityReport:
    """Full compatibility report for a pair.

    bride_name, groom_name: the two profile names.
    ashtakoota: the eight-factor compatibility score.
    manglik: the Manglik compatibility analysis.
    overall_verdict: a qualitative verdict (Highly Recommended,
        Recommended, Acceptable, Challenging, Not Recommended).
    recommendation: human-readable recommendation.
    """
    bride_name: str
    groom_name: str
    ashtakoota: AshtakootaResult
    manglik: ManglikPairResult
    overall_verdict: str
    recommendation: str


def _compute_overall_verdict(
    ashtakoota_total: int,
    manglik_compatibility: str,
) -> tuple[str, str]:
    """Compute overall verdict and recommendation.

    Returns (verdict, recommendation).
    """
    if ashtakoota_total >= 25:
        if manglik_compatibility == "Excellent":
            return (
                "Highly Recommended",
                "Both Ashtakoota and Manglik compatibility are excellent. "
                "This is a highly auspicious match.",
            )
        elif manglik_compatibility == "Good":
            return (
                "Recommended",
                "Ashtakoota compatibility is strong and Manglik Doshas "
                "cancel each other. This is a good match.",
            )
        else:
            return (
                "Recommended with Remedies",
                "Ashtakoota compatibility is strong, but the Manglik "
                "mismatch requires remedies before marriage.",
            )
    elif ashtakoota_total >= 18:
        if manglik_compatibility == "Excellent":
            return (
                "Acceptable",
                "Ashtakoota compatibility is acceptable and there is no "
                "Manglik concern. This match can proceed.",
            )
        elif manglik_compatibility == "Good":
            return (
                "Acceptable",
                "Ashtakoota compatibility is acceptable and Manglik Doshas "
                "cancel each other. This match can proceed.",
            )
        else:
            return (
                "Acceptable with Remedies",
                "Ashtakoota compatibility is acceptable, but the Manglik "
                "mismatch requires remedies before marriage.",
            )
    else:
        if manglik_compatibility == "Excellent":
            return (
                "Challenging",
                "Ashtakoota compatibility is below the acceptable threshold, "
                "but there is no Manglik concern. Consider additional "
                "compatibility factors before proceeding.",
            )
        elif manglik_compatibility == "Good":
            return (
                "Challenging",
                "Ashtakoota compatibility is below the acceptable threshold. "
                "Manglik Doshas cancel each other, but overall compatibility "
                "is weak.",
            )
        else:
            return (
                "Not Recommended",
                "Both Ashtakoota compatibility and Manglik compatibility are "
                "poor. This match is traditionally not recommended.",
            )


def compute_full_report(
    bride: CompatibilityProfile,
    groom: CompatibilityProfile,
    bride_positions: dict[Graha, PlanetPosition],
    groom_positions: dict[Graha, PlanetPosition],
    bride_ascendant: AscendantResult,
    groom_ascendant: AscendantResult,
) -> CompatibilityReport:
    """Compute the full compatibility report for a pair.

    Args:
        bride: bride's compatibility profile.
        groom: groom's compatibility profile.
        bride_positions: bride's natal positions.
        groom_positions: groom's natal positions.
        bride_ascendant: bride's Ascendant.
        groom_ascendant: groom's Ascendant.

    Returns:
        CompatibilityReport with Ashtakoota, Manglik, and verdict.
    """
    ashtakoota = compute_ashtakoota(bride, groom)
    manglik = compute_manglik_pair(
        bride=bride,
        groom=groom,
        bride_positions=bride_positions,
        groom_positions=groom_positions,
        bride_ascendant=bride_ascendant,
        groom_ascendant=groom_ascendant,
    )

    verdict, recommendation = _compute_overall_verdict(
        ashtakoota.total, manglik.compatibility
    )

    return CompatibilityReport(
        bride_name=bride.name,
        groom_name=groom.name,
        ashtakoota=ashtakoota,
        manglik=manglik,
        overall_verdict=verdict,
        recommendation=recommendation,
    )