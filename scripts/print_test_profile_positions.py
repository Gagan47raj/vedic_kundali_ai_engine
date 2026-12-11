"""Print the full graha + Ascendant output for the canonical test profile.

Run this script, then compare its output against an independent
Swiss Ephemeris reference (Astrodienst online calculator or verified
JHora screenshot) using:
- Lahiri ayanamsa
- Mean nodes
- Whole Sign houses
- 1999-11-16 18:00 UTC
- Delhi: 28.62137 N, 77.2148 E

Usage:
    cd backend
    python -m scripts.print_test_profile_positions
"""

from datetime import UTC, datetime

from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    julian_day,
    sidereal_ascendant,
    sidereal_graha_positions,
)
from app.domain.ephemeris.types import Graha
from app.core.config import get_settings


SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]


def format_position(longitude: float) -> str:
    sign_index = int(longitude // 30.0)
    degree = longitude - (sign_index * 30.0)
    return f"{SIGNS[sign_index]} {degree:.4f}°"


def main() -> None:
    settings = get_settings()
    configure_ephemeris_path(settings.ephemeris_path)

    # Canonical test profile
    jd = julian_day(1999, 11, 16, 18.0)
    lat, lon = 28.62137, 77.2148

    print(f"Test Profile: 1999-11-16 23:30 Asia/Kolkata → 18:00 UTC")
    print(f"Julian Day: {jd}")
    print(f"Location: Delhi ({lat} N, {lon} E)")
    print(f"Conventions: Lahiri ayanamsa, Mean nodes, Whole Sign")
    print()

    # Ascendant
    asc = sidereal_ascendant(jd, lat, lon)
    print(f"Ascendant: {format_position(asc.longitude)}")
    print()

    # Grahas
    positions = sidereal_graha_positions(jd)
    print(f"{'Graha':<10} {'Longitude':<12} {'Position':<25} {'Speed':<10}")
    print("-" * 60)
    for graha in Graha:
        pos = positions[graha]
        speed_str = f"{pos.speed_longitude:+.4f}"
        retro = "R" if pos.speed_longitude < 0 else ""
        print(
            f"{graha.name:<10} {pos.longitude:<12.4f} "
            f"{format_position(pos.longitude):<25} {speed_str} {retro}"
        )


if __name__ == "__main__":
    main()