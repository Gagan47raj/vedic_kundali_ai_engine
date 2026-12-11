"""Tithi — lunar day.

Based on the Moon-Sun longitudinal difference, divided into 30 tithis
of 12° each. Tithi 1-15 = Shukla Paksha (waxing), 16-30 = Krishna Paksha.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TithiResult:
    """Tithi calculation result.

    tithi_number: 1-30.
    tithi_name: the tithi name (e.g., "Ashtami").
    paksha: "Shukla" (waxing) or "Krishna" (waning).
    fraction_elapsed: fraction of the tithi elapsed (0-1).
    """
    tithi_number: int
    tithi_name: str
    paksha: str
    fraction_elapsed: float


# Tithi names (1-15, repeated for Krishna Paksha)
TITHI_NAMES: tuple[str, ...] = (
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami",
    "Shashthi", "Saptami", "Ashtami", "Navami", "Dashami",
    "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima/Amavasya",
)


def compute_tithi(
    sun_longitude: float,
    moon_longitude: float,
) -> TithiResult:
    """Compute Tithi from Sun and Moon longitudes.

    Args:
        sun_longitude: the Sun's sidereal longitude.
        moon_longitude: the Moon's sidereal longitude.

    Returns:
        TithiResult with tithi number, name, paksha, and fraction.
    """
    diff = (moon_longitude - sun_longitude) % 360.0
    tithi_number = int(diff / 12.0) + 1  # 1-30
    fraction_elapsed = (diff % 12.0) / 12.0

    if tithi_number <= 15:
        paksha = "Shukla"
        name_index = tithi_number - 1
    else:
        paksha = "Krishna"
        name_index = tithi_number - 16

    return TithiResult(
        tithi_number=tithi_number,
        tithi_name=TITHI_NAMES[name_index],
        paksha=paksha,
        fraction_elapsed=fraction_elapsed,
    )