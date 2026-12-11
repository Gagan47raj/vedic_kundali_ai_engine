"""Regenerate the golden transit snapshot for the test profile.

Run this ONLY when a deliberate change to the transit engine has
been made and reviewed. Commit the resulting JSON diff alongside
the code change.

Usage:
    cd backend
    python -m scripts.regenerate_transit_golden
"""

import json
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_ascendant,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.transits.timeline import build_transit_timeline


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
START = datetime(2025, 1, 1, 0, 0, 0, tzinfo=UTC)
END = datetime(2025, 12, 31, 23, 59, 59, tzinfo=UTC)

GOLDEN_PATH = (
    Path(__file__).resolve().parent.parent
    / "tests"
    / "fixtures"
    / "transit_golden.json"
)


def build_snapshot() -> dict:
    configure_ephemeris_path(get_settings().ephemeris_path)

    jd = utc_datetime_to_jd(BIRTH)
    natal_positions = sidereal_graha_positions(jd)
    natal_asc = sidereal_ascendant(jd, 28.62137, 77.2148)

    events = build_transit_timeline(
        natal_positions,
        natal_asc.sign_index,
        START,
        END,
        sample_days=1,
    )

    return {
        "profile": {
            "name": "Gagan",
            "date_of_birth": "1999-11-16",
            "time_of_birth": "23:30:00",
            "place_of_birth": "Delhi, India",
            "latitude": 28.62137,
            "longitude": 77.2148,
            "timezone": "Asia/Kolkata",
            "utc_birth_datetime": BIRTH.isoformat(),
        },
        "natal_ascendant_sign_index": natal_asc.sign_index,
        "range": {
            "start": START.isoformat(),
            "end": END.isoformat(),
        },
        "event_count": len(events),
        "events": [
            {
                "event_type": e.event_type,
                "event_date": e.event_date.isoformat(),
                "graha": e.graha.name,
                "description": e.description,
                "sign_index": e.sign_index,
                "sign_name": e.sign_name,
                "house_number": e.house_number,
                "natal_graha": e.natal_graha.name if e.natal_graha else None,
                "direction": e.direction,
            }
            for e in events
        ],
    }


def main() -> None:
    snapshot = build_snapshot()
    GOLDEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    GOLDEN_PATH.write_text(json.dumps(snapshot, indent=2) + "\n")
    print(f"Golden transit snapshot written to {GOLDEN_PATH}")
    print(f"Review the diff with: git diff {GOLDEN_PATH}")


if __name__ == "__main__":
    main()