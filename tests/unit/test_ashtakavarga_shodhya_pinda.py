"""Tests for Shodhya Pinda computation."""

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
from app.domain.veda.ashtakavarga.shodhana import apply_shodhana
from app.domain.veda.ashtakavarga.shodhya_pinda import (
    GRAHA_GUNAKARA,
    RASI_GUNAKARA,
    compute_all_shodhya_pinda,
    compute_shodhya_pinda,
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
def shodhana_results(natal):
    positions, asc = natal
    bavs = compute_all_bhinnashtakavarga(positions, asc)
    return {planet: apply_shodhana(bav) for planet, bav in bavs.items()}


@pytest.fixture(scope="module")
def shodhya_results(shodhana_results):
    return compute_all_shodhya_pinda(shodhana_results)


class TestConstants:
    def test_rasi_gunakara(self) -> None:
        assert len(RASI_GUNAKARA) == 12
        assert sum(RASI_GUNAKARA) == 7 + 10 + 8 + 4 + 10 + 5 + 7 + 8 + 9 + 5 + 11 + 12

    def test_graha_gunakara(self) -> None:
        assert len(GRAHA_GUNAKARA) == 7
        assert GRAHA_GUNAKARA[Graha.JUPITER] == 10
        assert GRAHA_GUNAKARA[Graha.MARS] == 8
        assert GRAHA_GUNAKARA[Graha.SUN] == 5


class TestShodhyaPinda:
    def test_all_seven_planets(self, shodhya_results) -> None:
        assert len(shodhya_results) == 7

    def test_all_positive(self, shodhya_results) -> None:
        for planet, result in shodhya_results.items():
            assert result.shodhya_pinda >= 0, f"{planet.name} is negative"

    def test_reduced_bindus_match(self, shodhya_results, shodhana_results) -> None:
        for planet, result in shodhya_results.items():
            assert result.reduced_bindus == shodhana_results[planet].ekadhipatya_bindus

    def test_rasi_products_correct(self, shodhya_results) -> None:
        for planet, result in shodhya_results.items():
            for i in range(12):
                expected = result.reduced_bindus[i] * RASI_GUNAKARA[i]
                assert result.rasi_gunakara_products[i] == expected


class TestTestProfile:
    def test_sun_shodhya_pinda(self, shodhya_results) -> None:
        sun = shodhya_results[Graha.SUN]
        assert sun.shodhya_pinda > 0

    def test_jupiter_shodhya_pinda(self, shodhya_results) -> None:
        jupiter = shodhya_results[Graha.JUPITER]
        assert jupiter.shodhya_pinda > 0

    def test_moon_shodhya_pinda(self, shodhya_results) -> None:
        moon = shodhya_results[Graha.MOON]
        assert moon.shodhya_pinda > 0

    def test_all_have_shodhya_pinda(self, shodhya_results) -> None:
        for planet, result in shodhya_results.items():
            assert result.shodhya_pinda > 0, f"{planet.name} is zero"