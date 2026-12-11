"""Dosha orchestrator — detects all implemented Doshas."""

from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.doshas.grahan_dosha import detect_grahan_dosha
from app.domain.veda.doshas.guru_chandal_dosha import detect_guru_chandal_dosha
from app.domain.veda.doshas.kaal_sarp_dosha import detect_kaal_sarp_dosha
from app.domain.veda.doshas.manglik_dosha import detect_manglik_dosha
from app.domain.veda.doshas.pitra_dosha import detect_pitra_dosha
from app.domain.veda.doshas.types import DoshaResult


def detect_all_doshas(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> list[DoshaResult]:
    """Detect all implemented Doshas.

    Returns a flat list of DoshaResult, sorted by name.
    """
    results: list[DoshaResult] = []

    results.extend(detect_manglik_dosha(natal_positions, ascendant))
    results.extend(detect_kaal_sarp_dosha(natal_positions))
    results.extend(detect_grahan_dosha(natal_positions))
    results.extend(detect_pitra_dosha(natal_positions, ascendant))
    results.extend(detect_guru_chandal_dosha(natal_positions))

    results.sort(key=lambda d: d.name)
    return results