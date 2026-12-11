"""Regenerate the golden Dasha snapshot for the test profile.

Run this ONLY when a deliberate change to the Dasha engine has been
made and reviewed. Commit the resulting JSON diff alongside the
code change.

Usage:
    cd backend
    python -m scripts.regenerate_dasha_golden
"""

import json
from datetime import UTC, datetime
from pathlib import Path

from app.domain.dasha.vimshottari import (
    build_dasha_tree,
    build_mahadasha_sequence,
    calculate_balance,
)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
MOON_LON = 304.384765

GOLDEN_PATH = (
    Path(__file__).resolve().parent.parent
    / "tests"
    / "fixtures"
    / "dasha_golden.json"
)


def build_snapshot() -> dict:
    balance = calculate_balance(MOON_LON)
    mahadashas = build_mahadasha_sequence(BIRTH, balance, cycles=1)
    tree = build_dasha_tree(BIRTH, MOON_LON, cycles=1)

    mahadasha_list = []
    for md in mahadashas:
        mahadasha_list.append({
            "lord": md.lord.name,
            "start_date": md.start_date.isoformat(),
            "end_date": md.end_date.isoformat(),
            "duration_years": round(md.duration_years, 9),
            "is_balance": md.is_balance,
        })

    # Count Antardashas and Pratyantardashas for sanity
    total_antardashas = sum(len(md.antardashas) for md in tree)
    total_pratyantardashas = sum(
        len(ad.pratyantardashas)
        for md in tree
        for ad in md.antardashas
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
        "moon_longitude": MOON_LON,
        "dasha_balance": {
            "nakshatra_name": balance.nakshatra_name,
            "nakshatra_lord": balance.nakshatra_lord.name,
            "degree_in_nakshatra": round(balance.degree_in_nakshatra, 6),
            "fraction_remaining": round(balance.fraction_remaining, 9),
            "balance_years": round(balance.balance_years, 9),
            "balance_days": round(balance.balance_days, 6),
        },
        "mahadashas": mahadasha_list,
        "total_antardashas": total_antardashas,
        "total_pratyantardashas": total_pratyantardashas,
    }


def main() -> None:
    snapshot = build_snapshot()
    GOLDEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    GOLDEN_PATH.write_text(json.dumps(snapshot, indent=2) + "\n")
    print(f"Golden Dasha snapshot written to {GOLDEN_PATH}")
    print(f"Review the diff with: git diff {GOLDEN_PATH}")


if __name__ == "__main__":
    main()