"""Full position validation for the canonical test profile.

VALIDATION GATE:
This test is SKIPPED until an independent reference is recorded below.
Do not remove the skip until you have:
1. Opened Astrodienst Swiss Ephemeris online calculator (or equivalent)
2. Set: Lahiri ayanamsa, Mean nodes, Whole Sign houses
3. Entered: 1999-11-16 18:00 UTC, Delhi (28.62137 N, 77.2148 E)
4. Copied the 10 positions (Ascendant + 9 grahas) into REFERENCE below
5. Committed the reference source URL/description to docs/CALCULATION_DISCREPANCIES.md

Why this gate exists:
The search results available during Phase 3.8 do NOT contain a verified
reference for this exact profile. The closest is a sunrise panchang for
16 Nov 1999 [citation:27], which is a different moment. Using it would be
dishonest. We wait for a valid reference rather than fabricate one.
"""

import pytest

from app.domain.ephemeris.adapter import (
    julian_day,
    sidereal_ascendant,
    sidereal_graha_positions,
)
from app.domain.ephemeris.types import Graha


# ===========================================================================
# REFERENCE — populate this after obtaining an independent calculation.
# Format: (sign_index, degree_in_sign). Sign index: 0=Aries, 4=Leo, etc.
# Example: (4, 5.23) means Leo 5.23°.
# ===========================================================================
REFERENCE: dict[str, tuple[int, float]] | None = {
    "ASC": None,  # not yet obtained from swetest houses
    "SUN": (7, 0.0785),
    "MOON": (10, 4.3848),
    "MERCURY": (6, 28.1313),
    "VENUS": (5, 14.4038),
    "MARS": (8, 28.8870),
    "JUPITER": (0, 3.0677),
    "SATURN": (0, 19.0343),
    "RAHU": (3, 13.6118),
    "KETU": (9, 13.6118),
}
# When populated, should look like:
# REFERENCE = {
#     "ASC": (4, 5.23),   # Leo 5.23°
#     "SUN": (7, 0.15),   # Scorpio 0.15°
#     "MOON": (5, 12.40), # Virgo 12.40°
#     ...
# }

REFERENCE_SOURCE = "https://www.astro.com/swisseph/swetest.htm"


TEST_JD = julian_day(1999, 11, 16, 18.0)
DELHI_LAT = 28.62137
DELHI_LON = 77.2148


def _sign_and_degree(longitude: float) -> tuple[int, float]:
    sign_index = int(longitude // 30.0)
    degree = longitude - (sign_index * 30.0)
    return sign_index, degree


@pytest.mark.skipif(
    REFERENCE is None,
    reason=f"Independent reference not yet recorded. {REFERENCE_SOURCE}",
)
class TestFullPositionReference:
    """Compare engine output to independent reference.

    Tolerance: 0.1° for planets, 1.0° for Ascendant (sensitive to
    exact coordinates and time).
    """
    @pytest.mark.skipif(
    REFERENCE is None or REFERENCE.get("ASC") is None,
    reason="Ascendant reference not yet recorded.",
    )
    def test_ascendant_matches_reference(self) -> None:
        assert REFERENCE is not None
        asc = sidereal_ascendant(TEST_JD, DELHI_LAT, DELHI_LON)
        sign, degree = _sign_and_degree(asc.longitude)
        ref_sign, ref_degree = REFERENCE["ASC"]
        assert sign == ref_sign, (
            f"Ascendant sign: got {sign}, expected {ref_sign}"
        )
        # Ascendant tolerance is wider due to coordinate sensitivity
        assert abs(degree - ref_degree) < 1.0, (
            f"Ascendant degree: got {degree:.2f}, expected {ref_degree:.2f}"
        )

    def test_grahas_match_reference(self) -> None:
        assert REFERENCE is not None
        positions = sidereal_graha_positions(TEST_JD)
        for graha in Graha:
            sign, degree = _sign_and_degree(positions[graha].longitude)
            ref_sign, ref_degree = REFERENCE[graha.name]
            assert sign == ref_sign, (
                f"{graha.name} sign: got {sign}, expected {ref_sign}"
            )
            assert abs(degree - ref_degree) < 0.1, (
                f"{graha.name} degree: got {degree:.2f}, expected {ref_degree:.2f}"
            )


class TestInternalConsistency:
    """Tests that do not require an external reference.

    These verify structural invariants that must hold regardless of
    which reference is used.
    """

    def test_ketu_opposite_rahu(self) -> None:
        positions = sidereal_graha_positions(TEST_JD)
        diff = abs(
            (positions[Graha.RAHU].longitude - positions[Graha.KETU].longitude) % 360.0
        )
        assert diff == pytest.approx(180.0, abs=1e-9)

    def test_all_longitudes_in_range(self) -> None:
        positions = sidereal_graha_positions(TEST_JD)
        for graha, pos in positions.items():
            assert 0.0 <= pos.longitude < 360.0

    def test_ascendant_in_range(self) -> None:
        asc = sidereal_ascendant(TEST_JD, DELHI_LAT, DELHI_LON)
        assert 0.0 <= asc.longitude < 360.0