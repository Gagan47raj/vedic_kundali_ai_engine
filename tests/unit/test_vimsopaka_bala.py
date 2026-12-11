"""Tests for Vimsopaka Bala computation."""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.vimsopaka_bala.vimsopaka_bala import (
    SHADVARGA_WEIGHTS,
    VimsopakaResult,
    compute_all_vimsopaka_bala,
    compute_vimsopaka_bala,
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def natal_positions() -> dict[Graha, PlanetPosition]:
    jd = utc_datetime_to_jd(BIRTH)
    return sidereal_graha_positions(jd)


class TestVimsopakaStructure:
    def test_all_seven_planets(self, natal_positions) -> None:
        results = compute_all_vimsopaka_bala(natal_positions)
        assert len(results) == 7

    def test_total_score_in_range(self, natal_positions) -> None:
        """Score must be in [0, 20]."""
        results = compute_all_vimsopaka_bala(natal_positions)
        for planet, result in results.items():
            assert 0.0 <= result.total_score <= 20.0, (
                f"{planet.name} score {result.total_score} outside [0, 20]"
            )

    def test_total_equals_sum_of_components(self, natal_positions) -> None:
        results = compute_all_vimsopaka_bala(natal_positions)
        for planet, result in results.items():
            expected = (
                result.d1_score + result.d2_score + result.d3_score
                + result.d9_score + result.d12_score + result.d30_score
            )
            assert result.total_score == pytest.approx(expected, abs=1e-6)

    def test_weights_sum_to_20(self) -> None:
        assert sum(SHADVARGA_WEIGHTS.values()) == 20.0


class TestVimsopakaTestProfile:
    def test_sun_score(self, natal_positions) -> None:
        sun = compute_vimsopaka_bala(Graha.SUN, natal_positions[Graha.SUN])
        assert 0.0 <= sun.total_score <= 20.0

    def test_moon_score(self, natal_positions) -> None:
        moon = compute_vimsopaka_bala(Graha.MOON, natal_positions[Graha.MOON])
        assert 0.0 <= moon.total_score <= 20.0

    def test_jupiter_score(self, natal_positions) -> None:
        jupiter = compute_vimsopaka_bala(Graha.JUPITER, natal_positions[Graha.JUPITER])
        assert 0.0 <= jupiter.total_score <= 20.0

    def test_saturn_score(self, natal_positions) -> None:
        saturn = compute_vimsopaka_bala(Graha.SATURN, natal_positions[Graha.SATURN])
        assert 0.0 <= saturn.total_score <= 20.0


class TestDignityMultipliers:
    def test_exalted_gets_full_weight(self) -> None:
        """Sun in Aries (exalted) D1 should score 6.0."""
        # Sun at 10° Aries (sign 0, exact exaltation)
        pos = PlanetPosition(10.0, 0.0, 1.0, 1.0)
        result = compute_vimsopaka_bala(Graha.SUN, pos)
        assert result.d1_score == 6.0

    def test_debilitated_gets_zero(self) -> None:
        """Sun in Libra (debilitated) D1 should score 0.0."""
        pos = PlanetPosition(190.0, 0.0, 1.0, 1.0)  # Libra
        result = compute_vimsopaka_bala(Graha.SUN, pos)
        assert result.d1_score == 0.0