
"""Tests for Bhinnashtakavarga computation.

Validates:
1. Each planet's BAV total matches its classical checksum.
2. Individual bindu counts are in [0, 8].
3. The test profile's BAV totals match classical checksums.
4. All seven BAVs are returned correctly.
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
    compute_bhinnashtakavarga,
)


EXPECTED_BAV_TOTALS = {
    Graha.SUN: 48,
    Graha.MOON: 49,
    Graha.MARS: 39,
    Graha.MERCURY: 54,
    Graha.JUPITER: 56,
    Graha.VENUS: 52,
    Graha.SATURN: 39,
}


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


class TestBVAChecksum:
    def test_each_planet_matches_classical_total(self, natal) -> None:
        positions, asc = natal

        for planet, expected_total in EXPECTED_BAV_TOTALS.items():
            bav = compute_bhinnashtakavarga(planet, positions, asc)

            assert bav.total == expected_total, (
                f"{planet.name} BAV total is {bav.total}, "
                f"expected {expected_total}"
            )

    def test_bindu_counts_in_range(self, natal) -> None:
        positions, asc = natal

        for planet in EXPECTED_BAV_TOTALS:
            bav = compute_bhinnashtakavarga(planet, positions, asc)

            for b in bav.bindus:
                assert 0 <= b <= 8, (
                    f"{planet.name} has bindu {b} outside [0, 8]"
                )


class TestBVATestProfile:
    """Pinned to the test profile's natal chart.

    These tests validate checksum consistency, not the entire
    calculation against an independently validated astrology source.
    """

    def test_sun_bav_total_48(self, natal) -> None:
        positions, asc = natal
        bav = compute_bhinnashtakavarga(Graha.SUN, positions, asc)
        assert bav.total == EXPECTED_BAV_TOTALS[Graha.SUN]

    def test_moon_bav_total_49(self, natal) -> None:
        positions, asc = natal
        bav = compute_bhinnashtakavarga(Graha.MOON, positions, asc)
        assert bav.total == EXPECTED_BAV_TOTALS[Graha.MOON]

    def test_saturn_bav_total_39(self, natal) -> None:
        positions, asc = natal
        bav = compute_bhinnashtakavarga(Graha.SATURN, positions, asc)
        assert bav.total == EXPECTED_BAV_TOTALS[Graha.SATURN]


class TestAllBAV:
    def test_compute_all_returns_seven(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhinnashtakavarga(positions, asc)

        assert len(results) == 7

        for planet in EXPECTED_BAV_TOTALS:
            assert planet in results

    def test_all_totals_match_classical_values(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhinnashtakavarga(positions, asc)

        for planet, bav in results.items():
            assert bav.total == EXPECTED_BAV_TOTALS[planet], (
                f"{planet.name}: {bav.total}, "
                f"expected {EXPECTED_BAV_TOTALS[planet]}"
            )
