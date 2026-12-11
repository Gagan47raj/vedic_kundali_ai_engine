"""Tests for Bhavabala computation."""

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
from app.domain.veda.bhavabala.bhavabala import (
    BhavabalaResult,
    compute_all_bhavabala,
    compute_bhavabala,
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


class TestBhavabalaStructure:
    def test_twelve_houses(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        assert len(results) == 12
        for h in range(1, 13):
            assert h in results

    def test_house_lord_present(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        for h, result in results.items():
            assert result.house_lord != ""

    def test_house_number_matches(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        for h, result in results.items():
            assert result.house_number == h


class TestBhavabalaValues:
    def test_bhavadhipati_positive(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        for h, result in results.items():
            assert result.bhavadhipati_bala >= 0

    def test_total_is_sum(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        for h, result in results.items():
            expected = (
                result.bhavadhipati_bala + result.bhava_yuti_bala
                + result.bhava_drishti_bala
            )
            assert result.total_rupas == pytest.approx(expected, abs=1e-6)


class TestTestProfile:
    def test_house_1_lord_moon(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        h1 = results[1]
        assert h1.house_lord == "Moon"
        assert h1.sign_name == "Cancer"

    def test_house_10_lord_mars(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        h10 = results[10]
        assert h10.house_lord == "Mars"
        assert h10.sign_name == "Aries"

    def test_all_houses_have_positive_bhavadhipati(self, natal) -> None:
        positions, asc = natal
        results = compute_all_bhavabala(positions, asc)
        for h, result in results.items():
            assert result.bhavadhipati_bala > 0, (
                f"House {h} has zero Bhavadhipati Bala"
            )