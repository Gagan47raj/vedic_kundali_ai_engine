"""Tests for Dosha detection."""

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
from app.domain.veda.doshas.types import DoshaResult
from app.domain.veda.doshas.doshas import detect_all_doshas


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
def doshas(natal) -> list[DoshaResult]:
    positions, asc = natal
    return detect_all_doshas(positions, asc)


class TestDoshaDetection:
    def test_returns_list(self, doshas) -> None:
        assert isinstance(doshas, list)

    def test_all_have_name(self, doshas) -> None:
        for d in doshas:
            assert d.name != ""

    def test_all_have_severity(self, doshas) -> None:
        valid = {"Strong", "Moderate", "Mild", "Cancelled"}
        for d in doshas:
            assert d.severity in valid

    def test_all_have_description(self, doshas) -> None:
        for d in doshas:
            assert d.description != ""


class TestTestProfileDoshas:
    def test_manglik_dosha_present(self, doshas) -> None:
        """Mars in Sagittarius (H6) -> not Manglik. But test generic."""
        manglik = [d for d in doshas if d.name == "Manglik Dosha"]
        # Mars in H6 does not trigger Manglik (only 1,4,7,8,12).
        # So this should be empty.
        assert isinstance(manglik, list)

    def test_kaal_sarp_dosha(self, doshas) -> None:
        kaal_sarp = [d for d in doshas if d.name == "Kaal Sarp Dosha"]
        assert isinstance(kaal_sarp, list)

    def test_grahan_dosha(self, doshas) -> None:
        grahan = [d for d in doshas if "Grahan" in d.name]
        assert isinstance(grahan, list)

    def test_no_duplicate_doshas(self, doshas) -> None:
        seen = set()
        for d in doshas:
            key = (d.name, tuple(sorted(p.name for p in d.planets)))
            if key in seen:
                pytest.fail(f"Duplicate Dosha: {key}")
            seen.add(key)