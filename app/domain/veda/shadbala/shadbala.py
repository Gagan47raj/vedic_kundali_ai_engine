"""Shadbala orchestrator — combines the six components.

Produces ShadbalaResult per planet with the total strength in rupas.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.shadbala.cheshta_bala import compute_cheshta_bala
from app.domain.veda.shadbala.dig_bala import compute_dig_bala
from app.domain.veda.shadbala.drik_bala import compute_drik_bala
from app.domain.veda.shadbala.kala_bala import compute_kala_bala
from app.domain.veda.shadbala.naisargika_bala import compute_naisargika_bala
from app.domain.veda.shadbala.sthana_bala import compute_sthana_bala


@dataclass(frozen=True)
class ShadbalaResult:
    """Complete Shadbala for one planet.

    planet: the planet.
    sthana_bala: positional strength.
    dig_bala: directional strength.
    kala_bala: temporal strength.
    cheshta_bala: motional strength.
    naisargika_bala: natural strength.
    drik_bala: aspectual strength.
    total_rupas: sum of all six components.
    """
    planet: Graha
    sthana_bala: float
    dig_bala: float
    kala_bala: float
    cheshta_bala: float
    naisargika_bala: float
    drik_bala: float
    total_rupas: float


def compute_shadbala(
    planet: Graha,
    position: PlanetPosition,
    ascendant: AscendantResult,
    is_day_birth: bool = True,
) -> ShadbalaResult:
    """Compute Shadbala for one planet.

    Simplified implementation: uses the Phase 8.5 components as
    specified. Full classical Shadbala (with Saptavargaja, all
    Kala Bala sub-components, etc.) is deferred to Phase 8.5b.
    """
    sthana = compute_sthana_bala(planet, position, ascendant.sign_index)
    dig = compute_dig_bala(planet, position, ascendant.sign_index)
    kala = compute_kala_bala(planet, is_day_birth)
    cheshta = compute_cheshta_bala(planet, position)
    naisargika = compute_naisargika_bala(planet)
    drik = compute_drik_bala(
        planet, {planet: position}, ascendant.sign_index
    )

    total = (
        sthana.total
        + dig.dig_bala
        + kala.kala_bala
        + cheshta.cheshta_bala
        + naisargika.naisargika_bala
        + drik.drik_bala
    )

    return ShadbalaResult(
        planet=planet,
        sthana_bala=sthana.total,
        dig_bala=dig.dig_bala,
        kala_bala=kala.kala_bala,
        cheshta_bala=cheshta.cheshta_bala,
        naisargika_bala=naisargika.naisargika_bala,
        drik_bala=drik.drik_bala,
        total_rupas=total,
    )