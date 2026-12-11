"""Yoga orchestrator — detects all implemented Yogas."""

from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.yogas.dhana_yogas import (
    detect_chandra_mangala_yoga,
    detect_lakshmi_yoga,
)
from app.domain.veda.yogas.mahapurusha_yogas import detect_mahapurusha_yogas
from app.domain.veda.yogas.nabhasa_yogas import detect_nabhasa_yogas
from app.domain.veda.yogas.raja_yogas import (
    detect_dharma_karmadhipati_yoga,
    detect_kendra_trikona_yoga,
    detect_benefic_in_kendra_yoga
)
from app.domain.veda.yogas.types import YogaResult


def detect_all_yogas(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[YogaResult]:
    """Detect all implemented Yogas.

    Returns a flat list of YogaResult, sorted by category and name.
    """
    results: list[YogaResult] = []

    results.extend(detect_kendra_trikona_yoga(natal_positions, ascendant))
    results.extend(detect_dharma_karmadhipati_yoga(natal_positions, ascendant))
    results.extend(detect_lakshmi_yoga(natal_positions, ascendant))
    results.extend(detect_chandra_mangala_yoga(natal_positions))
    results.extend(detect_mahapurusha_yogas(natal_positions, ascendant))
    results.extend(detect_nabhasa_yogas(natal_positions))
    results.extend(detect_benefic_in_kendra_yoga(natal_positions, ascendant))


    # Sort by category then name
    results.sort(key=lambda y: (y.category, y.name))
    return results