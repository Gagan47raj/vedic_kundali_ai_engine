"""Tests for sign ingress tracking.

Verifies that ingress detection correctly identifies when planets
cross sign boundaries within a date range.
"""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import configure_ephemeris_path
from app.domain.ephemeris.types import Graha
from app.domain.transits.ingresses import (
    IngressReport,
    find_all_ingresses_in_range,
    find_ingresses_in_range,
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


START_2025 = datetime(2025, 1, 1, tzinfo=UTC)
END_2025 = datetime(2025, 12, 31, tzinfo=UTC)


class TestSinglePlanetIngresses:
    def test_sun_has_twelve_ingresses(self) -> None:
        """Sun enters a new sign roughly every month -> ~12 per year."""
        ingresses = find_ingresses_in_range(
            Graha.SUN, START_2025, END_2025, sample_days=1
        )
        assert 10 <= len(ingresses) <= 14

    def test_saturn_has_one_ingress(self) -> None:
        """Saturn changes sign roughly once every 2.5 years."""
        ingresses = find_ingresses_in_range(
            Graha.SATURN, START_2025, END_2025, sample_days=5
        )
        assert len(ingresses) >= 1  # At least one ingress in 2025

    def test_jupiter_has_one_or_two_ingresses(self) -> None:
        """Jupiter changes sign roughly once per year."""
        ingresses = find_ingresses_in_range(
            Graha.JUPITER, START_2025, END_2025, sample_days=5
        )
        assert 0 <= len(ingresses) <= 3

    def test_moon_excluded_by_default(self) -> None:
        """Moon is excluded unless include_moon=True."""
        ingresses = find_ingresses_in_range(
            Graha.MOON, START_2025, END_2025
        )
        assert len(ingresses) == 0

    def test_moon_included_when_requested(self) -> None:
        """Moon ingresses ~146 times per year when included."""
        ingresses = find_ingresses_in_range(
            Graha.MOON, datetime(2025, 1, 1, tzinfo=UTC),
            datetime(2025, 2, 1, tzinfo=UTC),
            include_moon=True,
        )
        # Moon changes sign every ~2.5 days -> ~12 in a month
        assert 10 <= len(ingresses) <= 14


class TestIngressProperties:
    def test_from_and_to_differ(self) -> None:
        ingresses = find_ingresses_in_range(
            Graha.SUN, START_2025, END_2025, sample_days=1
        )
        for i in ingresses:
            assert i.from_sign_index != i.to_sign_index

    def test_direction_direct_for_sun(self) -> None:
        """Sun always moves direct (zodiacal forward)."""
        ingresses = find_ingresses_in_range(
            Graha.SUN, START_2025, END_2025, sample_days=1
        )
        for i in ingresses:
            assert i.direction == "direct"

    def test_ingress_dates_chronological(self) -> None:
        ingresses = find_ingresses_in_range(
            Graha.MERCURY, START_2025, END_2025, sample_days=1
        )
        for i in range(len(ingresses) - 1):
            assert ingresses[i].ingress_date <= ingresses[i + 1].ingress_date

    def test_sign_names_match(self) -> None:
        from app.domain.veda.sign import SIGN_NAMES
        ingresses = find_ingresses_in_range(
            Graha.JUPITER, START_2025, END_2025, sample_days=5
        )
        for i in ingresses:
            assert i.from_sign_name == SIGN_NAMES[i.from_sign_index]
            assert i.to_sign_name == SIGN_NAMES[i.to_sign_index]


class TestAllPlanetsIngresses:
    def test_all_returns_more_than_one_planet(self) -> None:
        ingresses = find_all_ingresses_in_range(
            START_2025, END_2025, sample_days=1
        )
        grahas = {i.graha for i in ingresses}
        assert len(grahas) >= 5  # At least 5 planets have ingresses

    def test_all_excludes_moon(self) -> None:
        ingresses = find_all_ingresses_in_range(
            START_2025, END_2025, sample_days=1
        )
        assert all(i.graha != Graha.MOON for i in ingresses)

    def test_all_chronological(self) -> None:
        ingresses = find_all_ingresses_in_range(
            START_2025, END_2025, sample_days=1
        )
        for i in range(len(ingresses) - 1):
            assert ingresses[i].ingress_date <= ingresses[i + 1].ingress_date