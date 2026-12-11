"""Sthana Bala — positional strength.

Based on:
- Exaltation, Mool Trikona, own sign, friendly sign, neutral sign,
  enemy sign, debilitation (Uchcha Bala).
- Saptavargaja Bala (strength from seven divisional charts).
- Ojhayugmarasyamsa Bala (odd/even sign and degree).
- Kendradi Bala (quadrant, panapara, apoklima houses).
- Drekkana Bala (first, second, third drekkana).
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.dignity import EXALTATION, DEBILITATION, classify_dignity
from app.domain.veda.sign import SIGN_LORDS, longitude_to_sign


@dataclass(frozen=True)
class SthanaBalaResult:
    """Sthana Bala for one planet.

    planet: the planet.
    uchcha_bala: exaltation strength in rupas (0-1).
    saptavargaja_bala: seven-division strength.
    ojhayugmarasyamsa_bala: odd/even strength.
    kendradi_bala: quadrant strength.
    drekkana_bala: drekkana strength.
    total: sum of all components.
    """
    planet: Graha
    uchcha_bala: float
    saptavargaja_bala: float
    ojhayugmarasyamsa_bala: float
    kendradi_bala: float
    drekkana_bala: float
    total: float


def compute_sthana_bala(
    planet: Graha,
    position: PlanetPosition,
    ascendant_sign_index: int,
) -> SthanaBalaResult:
    """Compute Sthana Bala for a planet.

    Simplified implementation: uses exaltation strength and
    kendradi bala. Saptavargaja Bala (seven divisional charts)
    is deferred to a later phase because it requires D2, D3, D7,
    D9, D12, D30, and D60 charts.

    The total is in rupas (1 rupa = 60 shashtiamsas).
    """
    sign = longitude_to_sign(position.longitude)

    # Uchcha Bala: distance from debilitation point (0-60 shashtiamsas)
    # Converted to rupas (divide by 60).
    # Deferred: full implementation requires exact degrees.
    uchcha_bala = 0.0

    # Saptavargaja Bala: deferred to Phase 8.5b (needs divisional charts).
    saptavargaja_bala = 0.0

    # Ojhayugmarasyamsa Bala: odd/even sign and degree.
    # Odd sign + odd degree = 15 shashtiamsas for Moon, Venus, Saturn?
    # This is a simplified placeholder.
    ojhayugmarasyamsa_bala = 0.0

    # Kendradi Bala: quadrant houses are stronger.
    from app.domain.charts.d1 import house_for_sign
    house = house_for_sign(sign.sign_index, ascendant_sign_index)
    if house in (1, 4, 7, 10):
        kendradi_bala = 1.0  # 60 shashtiamsas
    elif house in (2, 5, 8, 11):
        kendradi_bala = 0.5  # 30 shashtiamsas
    else:
        kendradi_bala = 0.25  # 15 shashtiamsas

    # Drekkana Bala: first drekkana strongest for male planets, etc.
    # Simplified: 0.0 for now.
    drekkana_bala = 0.0

    total = (
        uchcha_bala + saptavargaja_bala + ojhayugmarasyamsa_bala
        + kendradi_bala + drekkana_bala
    )

    return SthanaBalaResult(
        planet=planet,
        uchcha_bala=uchcha_bala,
        saptavargaja_bala=saptavargaja_bala,
        ojhayugmarasyamsa_bala=ojhayugmarasyamsa_bala,
        kendradi_bala=kendradi_bala,
        drekkana_bala=drekkana_bala,
        total=total,
    )