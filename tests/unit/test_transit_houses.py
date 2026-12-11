"""Tests for transit house comparison.

Test profile: natal Ascendant Cancer (sign index 3).
Natal houses: House 1 = Cancer, House 5 = Scorpio, House 10 = Aries.

Transit on 2025-01-01:
- Sun in Sagittarius (sign 8) -> House 6
- Moon in Aquarius (sign 10) -> House 8
- Saturn in Aquarius (sign 10) -> House 8
- Jupiter in Taurus (sign 1) -> House 11
"""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.transits.houses import TransitHouseReport, transit_houses_at


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH_JD = utc_datetime_to_jd(
    datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
)
TARGET = datetime(2025, 1, 1, 0, 0, 0, tzinfo=UTC)
NATAL_ASC_SIGN = 3  # Cancer


@pytest.fixture(scope="module")
def natal_positions() -> dict[Graha, PlanetPosition]:
    return sidereal_graha_positions(BIRTH_JD)


@pytest.fixture(scope="module")
def reports(natal_positions) -> list[TransitHouseReport]:
    return transit_houses_at(natal_positions, NATAL_ASC_SIGN, TARGET)


class TestReportStructure:
    def test_nine_reports(self, reports) -> None:
        assert len(reports) == 9

    def test_all_grahas_present(self, reports) -> None:
        grahas = {r.graha for r in reports}
        assert grahas == set(Graha)

    def test_houses_in_range(self, reports) -> None:
        for r in reports:
            assert 1 <= r.natal_house <= 12
            assert 1 <= r.transit_house <= 12


class TestTestProfileHouses:
    def test_sun_natal_house_5_transit_house_6(self, reports) -> None:
        """Sun natal Scorpio (H5), transit Sagittarius (H6)."""
        sun = next(r for r in reports if r.graha == Graha.SUN)
        assert sun.natal_house == 5
        assert sun.transit_house == 6
        assert sun.transit_sign_name == "Sagittarius"

    def test_moon_natal_house_8(self, reports) -> None:
        moon = next(r for r in reports if r.graha == Graha.MOON)
        assert moon.natal_house == 8

    def test_saturn_natal_house_10(self, reports) -> None:
        saturn = next(r for r in reports if r.graha == Graha.SATURN)
        assert saturn.natal_house == 10


class TestHouseLords:
    def test_house_6_lord_is_jupiter(self, reports) -> None:
        """House 6 = Sagittarius, lord Jupiter."""
        sun = next(r for r in reports if r.graha == Graha.SUN)
        assert sun.house_lord == "Jupiter"

    def test_house_10_lord_is_mars(self, reports) -> None:
        """House 10 = Aries, lord Mars."""
        # Find a report where transit_house == 10
        h10 = [r for r in reports if r.transit_house == 10]
        for r in h10:
            assert r.house_lord == "Mars"


class TestTransitSignLord:
    def test_transit_sign_lord_matches_sign(self, reports) -> None:
        from app.domain.veda.sign import SIGN_LORDS
        for r in reports:
            assert r.transit_sign_lord == SIGN_LORDS[r.transit_sign_index]


class TestHouseFormula:
    def test_transit_house_formula(self, reports) -> None:
        """transit_house = ((transit_sign - asc_sign) % 12) + 1"""
        for r in reports:
            expected = ((r.transit_sign_index - NATAL_ASC_SIGN) % 12) + 1
            assert r.transit_house == expected