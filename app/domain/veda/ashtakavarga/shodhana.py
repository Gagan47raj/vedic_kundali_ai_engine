"""Trikona and Ekadhipatya Shodhana (reduction rules).

Trikona Shodhana: for each group of three signs (1-5-9, 2-6-10,
3-7-11, 4-8-12), subtract the minimum bindu count from all three.

Ekadhipatya Shodhana: for sign pairs sharing the same lord, reduce
the higher bindu count to the lower, with edge cases for 0 and
"unreduced" signs (Saturn and Venus pairs).

Both reductions are applied per planet's BAV, not to SAV.
"""

from dataclasses import dataclass

from app.domain.ephemeris.types import Graha
from app.domain.veda.ashtakavarga.bhinnashtakavarga import (
    BhinnashtakavargaResult,
)
from app.domain.veda.sign import SIGN_LORDS


# Trikona groups: signs that form a triangle (1-5-9, 2-6-10, etc.)
# 0-based sign indices.
TRIKONA_GROUPS: tuple[tuple[int, int, int], ...] = (
    (0, 4, 8),   # Aries, Leo, Sagittarius
    (1, 5, 9),   # Taurus, Virgo, Capricorn
    (2, 6, 10),  # Gemini, Libra, Aquarius
    (3, 7, 11),  # Cancer, Scorpio, Pisces
)


# Sign pairs sharing the same lord (0-based sign indices).
# Cancer, Leo are single-ruler signs (no pair).
EKADHIPATYA_PAIRS: tuple[tuple[int, int], ...] = (
    (0, 7),   # Aries, Scorpio (Mars)
    (1, 6),   # Taurus, Libra (Venus)
    (2, 5),   # Gemini, Virgo (Mercury)
    (8, 11),  # Sagittarius, Pisces (Jupiter)
    (9, 10),  # Capricorn, Aquarius (Saturn)
)


# Signs excluded from Ekadhipatya reduction (8th house from Ascendant
# is sometimes excluded; this is a school-dependent choice).
# The project follows Raman's convention: no exclusion for the 8th house.
# Documented in CALCULATION_DISCREPANCIES.md.
EKADHIPATYA_EXCLUDED_SIGNS: frozenset[int] = frozenset()


@dataclass(frozen=True)
class ShodhanaResult:
    """Result of applying Shodhana to a BAV.

    planet: the planet whose BAV was reduced.
    original_bindus: the raw BAV bindus.
    trikona_bindus: the bindus after Trikona Shodhana.
    ekadhipatya_bindus: the bindus after both reductions.
    """
    planet: Graha
    original_bindus: tuple[int, ...]
    trikona_bindus: tuple[int, ...]
    ekadhipatya_bindus: tuple[int, ...]


def trikona_shodhana(bindus: tuple[int, ...]) -> tuple[int, ...]:
    """Apply Trikona Shodhana to a BAV.

    For each group of three signs (1-5-9, 2-6-10, 3-7-11, 4-8-12),
    subtract the minimum bindu count from all three.

    Returns a new tuple of 12 reduced bindus.
    """
    reduced = list(bindus)

    for group in TRIKONA_GROUPS:
        values = [reduced[i] for i in group]
        min_val = min(values)
        if min_val > 0:
            for i in group:
                reduced[i] -= min_val

    return tuple(reduced)


def _is_unreduced_pair(
    bindus: tuple[int, ...],
    original: tuple[int, ...],
    pair: tuple[int, int],
) -> bool:
    """Check if both signs in a pair are 'unreduced' (unchanged by Trikona).

    For Saturn and Venus pairs, if both signs have their original
    Trikona values, Ekadhipatya reduction is skipped.
    """
    for i in pair:
        if bindus[i] != original[i]:
            return False
    return True


def ekadhipatya_shodhana(
    bindus: tuple[int, ...],
    original_bindus: tuple[int, ...],
) -> tuple[int, ...]:
    """Apply Ekadhipatya Shodhana to a BAV.

    For each sign pair sharing the same lord, reduce the higher
    bindu count to the lower, with edge cases:
    - If one sign has 0 bindus, no reduction.
    - If both signs are "unreduced" (unchanged by Trikona) for
      Saturn and Venus pairs, no reduction.

    Args:
        bindus: the current (post-Trikona) bindus.
        original_bindus: the raw (pre-Trikona) bindus.

    Returns:
        New tuple of 12 reduced bindus.
    """
    reduced = list(bindus)

    for pair in EKADHIPATYA_PAIRS:
        i, j = pair
        # Skip if either sign is excluded
        if i in EKADHIPATYA_EXCLUDED_SIGNS or j in EKADHIPATYA_EXCLUDED_SIGNS:
            continue

        a, b = reduced[i], reduced[j]
        if a == 0 or b == 0:
            continue

        # Saturn and Venus pairs: skip if both are unreduced
        lord = SIGN_LORDS[i]
        if lord in ("Saturn", "Venus"):
            if _is_unreduced_pair(bindus, original_bindus, pair):
                continue

        # Reduce higher to lower
        if a > b:
            reduced[i] = b
        elif b > a:
            reduced[j] = a

    return tuple(reduced)


def apply_shodhana(
    bav: BhinnashtakavargaResult,
) -> ShodhanaResult:
    """Apply both Trikona and Ekadhipatya Shodhana to a BAV.

    Order: Trikona first, then Ekadhipatya (classical order).

    Args:
        bav: the raw BhinnashtakavargaResult.

    Returns:
        ShodhanaResult with original, trikona, and ekadhipatya bindus.
    """
    original = bav.bindus
    trikona = trikona_shodhana(original)
    ekadhipatya = ekadhipatya_shodhana(trikona, original)

    return ShodhanaResult(
        planet=bav.planet,
        original_bindus=original,
        trikona_bindus=trikona,
        ekadhipatya_bindus=ekadhipatya,
    )