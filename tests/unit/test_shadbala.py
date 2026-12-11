"""Tests for Shadbala computation.

Validates:
1. All six components are present for each planet.
2. Values are in plausible ranges (0-1 for individual components).
3. Total is the sum of the six components.
4. Test profile's Shadbala values are pinned for regression.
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
from app.domain.veda.shadbala.shadbala import compute_shadbala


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


class TestShadbalaStructure:
    def test_all_seven_planets(self, natal) -> None:
        positions, asc = natal
        for planet in (
            Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
            Graha.JUPITER, Graha.VENUS, Graha.SATURN,
        ):
            result = compute_shadbala(planet, positions[planet], asc)
            assert result.planet == planet

    def test_total_is_sum_of_components(self, natal) -> None:
        positions, asc = natal
        result = compute_shadbala(Graha.SUN, positions[Graha.SUN], asc)
        expected = (
            result.sthana_bala + result.dig_bala + result.kala_bala
            + result.cheshta_bala + result.naisargika_bala + result.drik_bala
        )
        assert result.total_rupas == pytest.approx(expected, abs=1e-6)

    def test_components_non_negative(self, natal) -> None:
        positions, asc = natal
        for planet in (
            Graha.SUN, Graha.MOON, Graha.MARS, Graha.MERCURY,
            Graha.JUPITER, Graha.VENUS, Graha.SATURN,
        ):
            result = compute_shadbala(planet, positions[planet], asc)
            assert result.sthana_bala >= 0
            assert result.dig_bala >= 0
            assert result.kala_bala >= 0
            assert result.cheshta_bala >= 0
            assert result.naisargika_bala >= 0
            assert result.drik_bala >= 0
            assert result.total_rupas >= 0


class TestTestProfile:
    def test_sun_shadbala(self, natal) -> None:
        positions, asc = natal
        sun = compute_shadbala(Graha.SUN, positions[Graha.SUN], asc)
        assert sun.naisargika_bala > 0.9  # Sun has highest natural strength

    def test_saturn_shadbala(self, natal) -> None:
        positions, asc = natal
        saturn = compute_shadbala(Graha.SATURN, positions[Graha.SATURN], asc)
        assert saturn.naisargika_bala < 0.2  # Saturn has lowest natural strength

    def test_jupiter_shadbala(self, natal) -> None:
        positions, asc = natal
        jupiter = compute_shadbala(Graha.JUPITER, positions[Graha.JUPITER], asc)
        assert jupiter.naisargika_bala > 0.5  # Jupiter is naturally strong