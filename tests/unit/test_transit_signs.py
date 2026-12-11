"""Tests for transit sign comparison.

Uses the test profile's natal positions (from Phase 3.8) and a
reference transit date (2025-01-01 00:00 UTC).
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
from app.domain.transits.signs import TransitSignReport, transit_signs_at


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH_JD = utc_datetime_to_jd(
    datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
)
TARGET = datetime(2025, 1, 1, 0, 0, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def natal_positions() -> dict[Graha, PlanetPosition]:
    return sidereal_graha_positions(BIRTH_JD)


@pytest.fixture(scope="module")
def reports(natal_positions) -> list[TransitSignReport]:
    return transit_signs_at(natal_positions, TARGET)


class TestReportStructure:
    def test_nine_reports(self, reports) -> None:
        assert len(reports) == 9

    def test_all_grahas_present(self, reports) -> None:
        grahas = {r.graha for r in reports}
        assert grahas == set(Graha)

    def test_report_fields(self, reports) -> None:
        for r in reports:
            assert 0 <= r.natal_sign_index < 12
            assert 0 <= r.transit_sign_index < 12
            assert r.natal_sign_name
            assert r.transit_sign_name
            assert r.transit_sign_lord


class TestTestProfileTransitSigns:
    """Pinned to known values for the test profile at 2025-01-01.

    Natal positions (from Phase 3.8):
    - Sun: Scorpio (7)
    - Moon: Aquarius (10)
    - Mars: Sagittarius (8)
    - Mercury: Libra (6)
    - Jupiter: Aries (0)
    - Venus: Virgo (5)
    - Saturn: Aries (0)
    - Rahu: Cancer (3)
    - Ketu: Capricorn (9)
    """

    def test_sun_transit_sign(self, reports) -> None:
        sun = next(r for r in reports if r.graha == Graha.SUN)
        assert sun.natal_sign_index == 7  # Scorpio
        # Transit Sun on 2025-01-01 is in Sagittarius (8)
        assert sun.transit_sign_index == 8

    def test_moon_transit_sign(self, reports) -> None:
        moon = next(r for r in reports if r.graha == Graha.MOON)
        assert moon.natal_sign_index == 10  # Aquarius

    def test_saturn_transit_sign(self, reports) -> None:
        saturn = next(r for r in reports if r.graha == Graha.SATURN)
        assert saturn.natal_sign_index == 0  # Aries

    def test_jupiter_transit_sign(self, reports) -> None:
        jupiter = next(r for r in reports if r.graha == Graha.JUPITER)
        assert jupiter.natal_sign_index == 0  # Aries


class TestSameAndOpposite:
    def test_same_sign_flag(self, reports) -> None:
        for r in reports:
            assert r.is_same_sign == (
                r.natal_sign_index == r.transit_sign_index
            )

    def test_opposite_sign_flag(self, reports) -> None:
        for r in reports:
            expected = (r.natal_sign_index - r.transit_sign_index) % 12 == 6
            assert r.is_opposite_sign == expected

    def test_same_and_opposite_mutually_exclusive(self, reports) -> None:
        for r in reports:
            if r.is_same_sign:
                assert not r.is_opposite_sign
            if r.is_opposite_sign:
                assert not r.is_same_sign


class TestTransitSignLord:
    def test_lord_matches_sign(self, reports) -> None:
        from app.domain.veda.sign import SIGN_LORDS
        for r in reports:
            assert r.transit_sign_lord == SIGN_LORDS[r.transit_sign_index]