"""Regenerate the golden snapshot for the canonical test profile.

Run this ONLY when a deliberate calculation change has been made and
reviewed. Commit the resulting JSON diff alongside the code change.

Usage:
    cd backend
    python -m scripts.regenerate_golden
"""

import json
from datetime import UTC
from pathlib import Path

from app.core.config import get_settings
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    julian_day,
    sidereal_ascendant,
    sidereal_graha_positions,
    _ensure_lahiri_mode,   # add this import
)
from app.domain.ephemeris.ayanamsa import lahiri_ayanamsa
from app.domain.ephemeris.retrograde import classify_all_retrograde
from app.domain.ephemeris.types import Graha
from app.domain.veda.nakshatra import longitude_to_nakshatra


GOLDEN_PATH = (
    Path(__file__).resolve().parent.parent
    / "tests"
    / "fixtures"
    / "test_profile_golden.json"
)


def build_snapshot() -> dict:
    settings = get_settings()
    configure_ephemeris_path(settings.ephemeris_path)
    _ensure_lahiri_mode() 

    jd = julian_day(1999, 11, 16, 18.0)
    config = AstrologyConfig()  # Mean nodes, Lahiri
    ayanamsa = lahiri_ayanamsa(jd)

    asc = sidereal_ascendant(jd, 28.62137, 77.2148)
    positions = sidereal_graha_positions(jd, config)
    retro = classify_all_retrograde(positions)

    grahas = {}
    for graha in Graha:
        pos = positions[graha]
        nak = longitude_to_nakshatra(pos.longitude)
        grahas[graha.name] = {
            "longitude": round(pos.longitude, 6),
            "latitude": round(pos.latitude, 6),
            "speed_longitude": round(pos.speed_longitude, 6),
            "is_retrograde": retro[graha].is_retrograde,
            "nakshatra": nak.nakshatra_name,
            "nakshatra_index": nak.nakshatra_index,
            "pada": nak.pada,
            "nakshatra_lord": nak.lord,
        }

    return {
        "profile": {
            "name": "Gagan",
            "date_of_birth": "1999-11-16",
            "time_of_birth": "23:30:00",
            "place_of_birth": "Delhi, India",
            "latitude": 28.62137,
            "longitude": 77.2148,
            "timezone": "Asia/Kolkata",
            "utc_birth_datetime": "1999-11-16T18:00:00+00:00",
        },
        "conventions": {
            "ayanamsa": "LAHIRI",
            "node_type": config.node_type.value,
            "house_system": "WHOLE_SIGN",
            "zodiac": "SIDEREAL",
        },
        "julian_day": round(jd, 6),
        "ayanamsa_degrees": round(ayanamsa, 6),
        "ascendant": {
            "longitude": round(asc.longitude, 6),
            "sign_index": asc.sign_index,
            "degree_in_sign": round(asc.degree_in_sign, 6),
            "mc_longitude": round(asc.mc_longitude, 6),
        },
        "grahas": grahas,
    }


def main() -> None:
    snapshot = build_snapshot()
    GOLDEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    GOLDEN_PATH.write_text(json.dumps(snapshot, indent=2) + "\n")
    print(f"Golden snapshot written to {GOLDEN_PATH}")
    print(f"Review the diff with: git diff {GOLDEN_PATH}")


if __name__ == "__main__":
    main()