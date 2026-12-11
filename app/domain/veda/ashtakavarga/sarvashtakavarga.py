"""Sarvashtakavarga (SAV) computation.

SAV is the element-wise sum of the seven Bhinnashtakavarga tables.
The total across all 12 signs is always 337 — the classical checksum.

SAV is used in transit analysis: signs with 30+ bindus are strong,
25-30 average, below 25 weak.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.ashtakavarga.bhinnashtakavarga import (
    compute_all_bhinnashtakavarga,
)
from app.domain.veda.sign import SIGN_NAMES


# The seven planets whose BAVs contribute to SAV.
# Lagna is excluded from SAV (it is a reference point, not a planet).
SAV_PLANETS: tuple[Graha, ...] = (
    Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
    Graha.JUPITER, Graha.VENUS, Graha.SATURN,
)

# Classical SAV total checksum.
SAV_TOTAL_CHECKSUM: int = 337


@dataclass(frozen=True)
class SarvashtakavargaResult:
    """Sarvashtakavarga for all 12 signs.

    bindus: tuple of 12 ints, one per sign (index 0 = Aries).
    total: sum of bindus (must be 337).
    sign_totals: dict of sign name -> bindu count.
    """
    bindus: tuple[int, ...]
    total: int
    sign_totals: dict[str, int]


def compute_sarvashtakavarga(
    natal_positions: dict[Graha, PlanetPosition],
    ascendant: AscendantResult,
) -> SarvashtakavargaResult:
    """Compute Sarvashtakavarga by summing the seven BAVs.

    Args:
        natal_positions: dict of Graha -> PlanetPosition from birth.
        ascendant: AscendantResult for the Lagna reference.

    Returns:
        SarvashtakavargaResult with 12 bindu counts, total, and
        per-sign breakdown.
    """
    bav_results = compute_all_bhinnashtakavarga(natal_positions, ascendant)

    # Element-wise sum across the seven planets
    sav_bindus = [0] * 12
    for planet in SAV_PLANETS:
        bav = bav_results[planet]
        for i in range(12):
            sav_bindus[i] += bav.bindus[i]

    total = sum(sav_bindus)

    sign_totals = {
        SIGN_NAMES[i]: sav_bindus[i] for i in range(12)
    }

    return SarvashtakavargaResult(
        bindus=tuple(sav_bindus),
        total=total,
        sign_totals=sign_totals,
    )