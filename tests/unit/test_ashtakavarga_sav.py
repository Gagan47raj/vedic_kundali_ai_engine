"""Tests for Sarvashtakavarga computation.

Validates:
1. SAV total = 337 (classical checksum).
2. SAV bindus are element-wise sums of the seven BAVs.
3. Test profile's SAV values are internally consistent.
"""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_ascendant,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.ashtakavarga.bhinnashtakavarga import (
    compute_all_bhinnashtakavarga,
)
from app.domain.veda.ashtakavarga.sarvashtakavarga import (
    SAV_PLANETS,
    SAV_TOTAL_CHECKSUM,
    compute_sarvashtakavarga,
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def natal() -> tuple[dict[Graha, PlanetPosition], AscendantResult]:
    jd = utc_datetime_to_jd(BIRTH)
    positions = sidereal_graha_positions(jd)
    asc = sidereal_ascendant(jd, 28.62137, 77.2148)
    return positions, asc


class TestSAVChecksum:
    def test_total_is_337(self, natal) -> None:
        positions, asc = natal
        sav = compute_sarvashtakavarga(positions, asc)
        assert sav.total == SAV_TOTAL_CHECKSUM, (
            f"SAV total is {sav.total}, expected {SAV_TOTAL_CHECKSUM}"
        )

    def test_bindu_counts_in_range(self, natal) -> None:
        positions, asc = natal
        sav = compute_sarvashtakavarga(positions, asc)
        for b in sav.bindus:
            # Each sign can have at most 7 planets × 8 references = 56 bindus
            assert 0 <= b <= 56, f"SAV bindu {b} outside plausible range"


class TestSAVAggregation:
    def test_elementwise_sum_matches_bavs(self, natal) -> None:
        positions, asc = natal
        bavs = compute_all_bhinnashtakavarga(positions, asc)
        sav = compute_sarvashtakavarga(positions, asc)

        for i in range(12):
            expected = sum(bavs[p].bindus[i] for p in SAV_PLANETS)
            assert sav.bindus[i] == expected, (
                f"Sign {i}: SAV {sav.bindus[i]} != BAV sum {expected}"
            )

    def test_sign_totals_match_bindus(self, natal) -> None:
        positions, asc = natal
        sav = compute_sarvashtakavarga(positions, asc)
        from app.domain.veda.sign import SIGN_NAMES
        for i in range(12):
            assert sav.sign_totals[SIGN_NAMES[i]] == sav.bindus[i]


class TestSAVTestProfile:
    def test_sav_total_337(self, natal) -> None:
        positions, asc = natal
        sav = compute_sarvashtakavarga(positions, asc)
        assert sav.total == 337

    def test_twelve_signs_present(self, natal) -> None:
        positions, asc = natal
        sav = compute_sarvashtakavarga(positions, asc)
        assert len(sav.bindus) == 12
        assert len(sav.sign_totals) == 12