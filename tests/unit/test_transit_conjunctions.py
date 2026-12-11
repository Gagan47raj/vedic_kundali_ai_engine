"""Tests for transit conjunctions over natal planets.

Test profile on 2025-01-01:
- Sun in Sagittarius (natal Mars in Sagittarius) -> Sun over Mars
- Saturn in Aquarius (natal Moon in Aquarius) -> Saturn over Moon
- Moon in Aquarius (natal Moon in Aquarius) -> self, excluded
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
from app.domain.transits.conjunctions import (
    TransitConjunctionReport,
    transit_conjunctions_at,
)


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
def conjunctions(natal_positions) -> list[TransitConjunctionReport]:
    return transit_conjunctions_at(natal_positions, NATAL_ASC_SIGN, TARGET)


class TestConjunctionDetection:
    def test_sun_over_mars(self, conjunctions) -> None:
        """Sun transit in Sagittarius (natal Mars sign)."""
        sun_mars = [
            c for c in conjunctions
            if c.transit_graha == Graha.SUN and c.natal_graha == Graha.MARS
        ]
        assert len(sun_mars) == 1
        c = sun_mars[0]
        assert c.sign_name == "Sagittarius"
        assert c.sign_index == 8

    def test_saturn_over_moon(self, conjunctions) -> None:
        """Saturn transit in Aquarius (natal Moon sign)."""
        sat_moon = [
            c for c in conjunctions
            if c.transit_graha == Graha.SATURN and c.natal_graha == Graha.MOON
        ]
        assert len(sat_moon) == 1
        c = sat_moon[0]
        assert c.sign_name == "Aquarius"
        assert c.sign_index == 10

    def test_self_conjunctions_excluded(self, conjunctions) -> None:
        for c in conjunctions:
            assert c.transit_graha != c.natal_graha

    def test_all_conjunctions_same_sign(self, conjunctions, natal_positions) -> None:
        """Each conjunction must be in the natal sign of the natal graha."""
        from app.domain.veda.sign import longitude_to_sign
        for c in conjunctions:
            natal_sign = longitude_to_sign(
                natal_positions[c.natal_graha].longitude
            ).sign_index
            assert natal_sign == c.sign_index


class TestConjunctionHouse:
    def test_sun_mars_conjunction_house_6(self, conjunctions) -> None:
        """Sagittarius is House 6 from Cancer Ascendant."""
        sun_mars = [
            c for c in conjunctions
            if c.transit_graha == Graha.SUN and c.natal_graha == Graha.MARS
        ][0]
        assert sun_mars.house_number == 6

    def test_saturn_moon_conjunction_house_8(self, conjunctions) -> None:
        """Aquarius is House 8 from Cancer Ascendant."""
        sat_moon = [
            c for c in conjunctions
            if c.transit_graha == Graha.SATURN and c.natal_graha == Graha.MOON
        ][0]
        assert sat_moon.house_number == 8


class TestConjunctionSignLord:
    def test_lord_matches_sign(self, conjunctions) -> None:
        from app.domain.veda.sign import SIGN_LORDS
        for c in conjunctions:
            assert c.transit_sign_lord == SIGN_LORDS[c.sign_index]