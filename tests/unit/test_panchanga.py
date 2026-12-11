"""Tests for Panchanga computation."""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.panchanga.karana import compute_karana
from app.domain.veda.panchanga.panchanga import compute_panchanga
from app.domain.veda.panchanga.tithi import compute_tithi
from app.domain.veda.panchanga.vara import compute_vara
from app.domain.veda.panchanga.yoga import compute_yoga


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def positions() -> dict[Graha, PlanetPosition]:
    jd = utc_datetime_to_jd(BIRTH)
    return sidereal_graha_positions(jd)


class TestTithi:
    def test_tithi_number_range(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        tithi = compute_tithi(sun, moon)
        assert 1 <= tithi.tithi_number <= 30

    def test_tithi_name(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        tithi = compute_tithi(sun, moon)
        assert tithi.tithi_name != ""

    def test_paksha(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        tithi = compute_tithi(sun, moon)
        assert tithi.paksha in ("Shukla", "Krishna")

    def test_test_profile_tithi(self, positions) -> None:
        """Moon 304.38, Sun 210.08 -> diff 94.31 -> Tithi 8 (Ashtami)."""
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        tithi = compute_tithi(sun, moon)
        assert tithi.tithi_number == 8
        assert tithi.tithi_name == "Ashtami"
        assert tithi.paksha == "Shukla"


class TestYoga:
    def test_yoga_number_range(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        yoga = compute_yoga(sun, moon)
        assert 1 <= yoga.yoga_number <= 27

    def test_test_profile_yoga(self, positions) -> None:
        """Sun 210.08 + Moon 304.38 = 514.46 -> mod 360 = 154.46 -> Yoga 12."""
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        yoga = compute_yoga(sun, moon)
        assert yoga.yoga_number == 12
        assert yoga.yoga_name == "Dhruva"


class TestKarana:
    def test_karana_number_range(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        karana = compute_karana(sun, moon)
        assert 1 <= karana.karana_number <= 60

    def test_karana_name(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        karana = compute_karana(sun, moon)
        assert karana.karana_name != ""

    def test_test_profile_karana(self, positions) -> None:
        """Diff 94.31 -> Karana 16 (Taitila)."""
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        karana = compute_karana(sun, moon)
        assert karana.karana_number == 16
        assert karana.karana_name == "Bava"


class TestVara:
    def test_vara_sunday(self) -> None:
        dt = datetime(2025, 1, 5, tzinfo=UTC)  # Sunday
        vara = compute_vara(dt)
        assert vara.vara_name == "Sunday"
        assert vara.ruling_planet == "Sun"

    def test_vara_tuesday(self) -> None:
        dt = datetime(1999, 11, 16, tzinfo=UTC)  # Tuesday
        vara = compute_vara(dt)
        assert vara.vara_name == "Tuesday"
        assert vara.ruling_planet == "Mars"

    def test_vara_saturday(self) -> None:
        dt = datetime(2025, 1, 4, tzinfo=UTC)  # Saturday
        vara = compute_vara(dt)
        assert vara.vara_name == "Saturday"
        assert vara.ruling_planet == "Saturn"


class TestPanchanga:
    def test_all_five_limbs(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        p = compute_panchanga(sun, moon, BIRTH)
        assert p.tithi is not None
        assert p.nakshatra is not None
        assert p.yoga is not None
        assert p.karana is not None
        assert p.vara is not None

    def test_test_profile_panchanga(self, positions) -> None:
        sun = positions[Graha.SUN].longitude
        moon = positions[Graha.MOON].longitude
        p = compute_panchanga(sun, moon, BIRTH)
        assert p.tithi.tithi_number == 8
        assert p.nakshatra.nakshatra_name == "Dhanishta"
        assert p.nakshatra.pada == 4
        assert p.vara.vara_name == "Tuesday"