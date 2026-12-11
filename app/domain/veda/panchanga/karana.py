"""Karana — half-tithi.

60 half-tithis per lunar month. 11 Karana types:
7 movable (Chara) and 4 fixed (Sthira).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class KaranaResult:
    """Karana calculation result.

    karana_number: 1-60.
    karana_name: the Karana name.
    is_movable: whether it's a movable (Chara) or fixed (Sthira) Karana.
    """
    karana_number: int
    karana_name: str
    is_movable: bool


# 7 movable Karanas
MOVABLE_KARANAS: tuple[str, ...] = (
    "Bava", "Balava", "Kaulava", "Taitila",
    "Gara", "Vanija", "Vishti",
)

# 4 fixed Karanas
FIXED_KARANAS: tuple[str, ...] = (
    "Shakuni", "Chatushpada", "Naga", "Kimstughna",
)


def compute_karana(
    sun_longitude: float,
    moon_longitude: float,
) -> KaranaResult:
    """Compute Karana from Sun and Moon longitudes.

    Karana 1 = Kimstughna (fixed)
    Karana 2-58 = movable cycle
    Karana 59-60 = fixed
    """
    diff = (moon_longitude - sun_longitude) % 360.0
    karana_number = int(diff / 6.0) + 1  # 1-60

    if karana_number == 1:
        name = "Kimstughna"
        is_movable = False
    elif karana_number in (59, 60):
        name = FIXED_KARANAS[(karana_number - 59) + 2]
        is_movable = False
    else:
        idx = (karana_number - 2) % 7
        name = MOVABLE_KARANAS[idx]
        is_movable = True

    return KaranaResult(
        karana_number=karana_number,
        karana_name=name,
        is_movable=is_movable,
    )