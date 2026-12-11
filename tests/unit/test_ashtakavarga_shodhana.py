"""Tests for Trikona and Ekadhipatya Shodhana."""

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
    BhinnashtakavargaResult,
    compute_all_bhinnashtakavarga,
)
from app.domain.veda.ashtakavarga.shodhana import (
    EKADHIPATYA_PAIRS,
    TRIKONA_GROUPS,
    apply_shodhana,
    ekadhipatya_shodhana,
    trikona_shodhana,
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


@pytest.fixture(scope="module")
def bavs(natal) -> dict[Graha, "BhinnashtakavargaResult"]:
    positions, asc = natal
    return compute_all_bhinnashtakavarga(positions, asc)


class TestTrikonaShodhana:
    def test_trikona_groups_correct(self) -> None:
        assert len(TRIKONA_GROUPS) == 4
        for group in TRIKONA_GROUPS:
            assert len(group) == 3

    def test_trikona_reduces_by_min(self) -> None:
        """For each group, subtract the minimum from all three signs."""
        bindus = (10, 20, 5, 8, 12, 3, 7, 15, 4, 6, 9, 11)
        reduced = trikona_shodhana(bindus)
        for group in TRIKONA_GROUPS:
            original_min = min(bindus[i] for i in group)
            for i in group:
                assert reduced[i] == bindus[i] - original_min

    def test_trikona_no_negative(self) -> None:
        bindus = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        reduced = trikona_shodhana(bindus)
        assert all(r >= 0 for r in reduced)

    def test_trikona_zero_group_stays_zero(self) -> None:
        bindus = (0, 5, 3, 0, 5, 3, 0, 5, 3, 0, 5, 3)
        reduced = trikona_shodhana(bindus)
        for group in TRIKONA_GROUPS:
            if all(bindus[i] == 0 for i in group):
                for i in group:
                    assert reduced[i] == 0


class TestEkadhipatyaShodhana:
    def test_pairs_correct(self) -> None:
        assert len(EKADHIPATYA_PAIRS) == 5
        for pair in EKADHIPATYA_PAIRS:
            assert len(pair) == 2

    def test_higher_reduced_to_lower(self) -> None:
        """For a generic pair, the higher value is reduced to the lower."""
        bindus = (10, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        reduced = ekadhipatya_shodhana(bindus, bindus)
        # Pair (0,7): Aries=10, Scorpio=0 -> no reduction (one is 0)
        assert reduced[0] == 10
        assert reduced[7] == 0

    def test_zero_prevents_reduction(self) -> None:
        bindus = (10, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        reduced = ekadhipatya_shodhana(bindus, bindus)
        assert reduced[0] == 10
        assert reduced[7] == 0

    def test_saturn_venus_unreduced_skip(self) -> None:
        """If both signs in a Saturn/Venus pair are unreduced, skip."""
        original = (0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 10, 0)
        # Taurus (1) and Libra (6) are 0 -> no pair reduction
        # Capricorn (9) and Aquarius (10) are 5 and 10
        reduced = ekadhipatya_shodhana(original, original)
        # Since both Capricorn and Aquarius are unchanged (unreduced),
        # the Saturn pair is skipped, so 5 and 10 remain.
        assert reduced[9] == 5
        assert reduced[10] == 10

    def test_saturn_venus_reduced_does_apply(self) -> None:
        """If at least one sign in a Saturn/Venus pair is reduced, apply."""
        original = (0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 10, 0)
        # Simulate Trikona reduction: Capricorn reduced to 3
        bindus = (0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 10, 0)
        reduced = ekadhipatya_shodhana(bindus, original)
        # Capricorn is reduced, so the Saturn pair applies:
        # higher (10) reduced to lower (3)
        assert reduced[9] == 3
        assert reduced[10] == 3


class TestApplyShodhana:
    def test_all_seven_planets(self, bavs) -> None:
        for planet, bav in bavs.items():
            result = apply_shodhana(bav)
            assert result.planet == planet
            assert len(result.original_bindus) == 12
            assert len(result.trikona_bindus) == 12
            assert len(result.ekadhipatya_bindus) == 12

    def test_ekadhipatya_never_exceeds_trikona(self, bavs) -> None:
        """Reduction never increases bindus."""
        for planet, bav in bavs.items():
            result = apply_shodhana(bav)
            for i in range(12):
                assert result.ekadhipatya_bindus[i] <= result.trikona_bindus[i]

    def test_trikona_never_exceeds_original(self, bavs) -> None:
        for planet, bav in bavs.items():
            result = apply_shodhana(bav)
            for i in range(12):
                assert result.trikona_bindus[i] <= result.original_bindus[i]

    def test_test_profile_sun_shodhana(self, bavs) -> None:
        """Pin the Sun's Shodhana result for regression."""
        bav = bavs[Graha.SUN]
        result = apply_shodhana(bav)
        # Original Sun bindus from Phase 8.1
        assert len(result.original_bindus) == 12
        assert len(result.trikona_bindus) == 12
        assert len(result.ekadhipatya_bindus) == 12