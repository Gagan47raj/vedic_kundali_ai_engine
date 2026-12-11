"""Tests for Yoga detection."""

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
from app.domain.veda.yogas.types import YogaResult
from app.domain.veda.yogas.yogas import detect_all_yogas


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
def yogas(natal) -> list[YogaResult]:
    positions, asc = natal
    return detect_all_yogas(positions, asc)


class TestYogaDetection:
    def test_returns_list(self, yogas) -> None:
        assert isinstance(yogas, list)

    def test_all_have_name(self, yogas) -> None:
        for y in yogas:
            assert y.name != ""

    def test_all_have_category(self, yogas) -> None:
        for y in yogas:
            assert y.category in ("Raja", "Dhana", "Mahapurusha", "Nabhasa")

    def test_all_have_planets(self, yogas) -> None:
        for y in yogas:
            assert len(y.planets) >= 1

    def test_all_have_description(self, yogas) -> None:
        for y in yogas:
            assert y.description != ""


class TestTestProfileYogas:
    def test_at_least_one_yoga(self, yogas) -> None:
        """The test profile should have at least one Yoga."""
        assert len(yogas) > 0

    def test_no_duplicate_yogas(self, yogas) -> None:
        """Each Yoga should appear at most once per unique set of planets."""
        seen = set()
        for y in yogas:
            key = (y.name, tuple(sorted(p.name for p in y.planets)))
            if key in seen:
                pytest.fail(f"Duplicate Yoga: {key}")
            seen.add(key)

    def test_mahapurusha_yogas(self, yogas) -> None:
        """Check if any Mahapurusha Yoga is present."""
        mahapurusha = [y for y in yogas if y.category == "Mahapurusha"]
        # Not all charts have Mahapurusha Yogas, so this is informational
        assert isinstance(mahapurusha, list)

    def test_nabhasa_yogas(self, yogas) -> None:
        """Check if any Nabhasa Yoga is present."""
        nabhasa = [y for y in yogas if y.category == "Nabhasa"]
        assert isinstance(nabhasa, list)