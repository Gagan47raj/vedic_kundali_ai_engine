"""Tests for Antardasha sequence construction.

Test profile: Mars Mahadasha balance 1.1977 years.
Antardasha durations for Mars Mahadasha:
- Mars:   1.1977 × (7/120) = 0.0699 years = ~25.5 days
- Rahu:   1.1977 × (18/120) = 0.1797 years = ~65.6 days
- Jupiter:1.1977 × (16/120) = 0.1597 years = ~58.3 days
- Saturn: 1.1977 × (19/120) = 0.1896 years = ~69.3 days
- Mercury:1.1977 × (17/120) = 0.1697 years = ~62.0 days
- Ketu:   1.1977 × (7/120) = 0.0699 years = ~25.5 days
- Venus:  1.1977 × (20/120) = 0.1996 years = ~72.9 days
- Sun:    1.1977 × (6/120) = 0.0599 years = ~21.9 days
- Moon:   1.1977 × (10/120) = 0.0998 years = ~36.5 days
"""

from datetime import UTC, datetime

import pytest

from app.domain.dasha.vimshottari import (
    DASHA_YEAR_DAYS,
    VIMSHOTTARI_YEARS,
    AntardashaPeriod,
    MahadashaPeriod,
    build_antardasha_sequence,
    calculate_balance,
)
from app.domain.ephemeris.types import Graha


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
MOON_LON = 304.384765


@pytest.fixture
def balance():
    return calculate_balance(MOON_LON)


@pytest.fixture
def mars_mahadasha(balance) -> MahadashaPeriod:
    """Build the Mars balance Mahadasha for the test profile."""
    from app.domain.dasha.vimshottari import build_mahadasha_sequence
    seq = build_mahadasha_sequence(BIRTH, balance, cycles=1)
    return seq[0]  # Mars balance


@pytest.fixture
def antardashas(mars_mahadasha) -> list[AntardashaPeriod]:
    return build_antardasha_sequence(mars_mahadasha)


class TestAntardashaCount:
    def test_nine_antardashas_per_mahadasha(self, antardashas) -> None:
        assert len(antardashas) == 9

    def test_all_antardashas_belong_to_mars(self, antardashas) -> None:
        for period in antardashas:
            assert period.mahadasha_lord == Graha.MARS


class TestAntardashaOrder:
    def test_starts_with_mars(self, antardashas) -> None:
        assert antardashas[0].lord == Graha.MARS

    def test_follows_vimshottari_sequence_from_mars(self, antardashas) -> None:
        expected = [
            "Mars", "Rahu", "Jupiter", "Saturn", "Mercury",
            "Ketu", "Venus", "Sun", "Moon",
        ]
        reverse = {
            Graha.MARS: "Mars", Graha.RAHU: "Rahu",
            Graha.JUPITER: "Jupiter", Graha.SATURN: "Saturn",
            Graha.MERCURY: "Mercury", Graha.KETU: "Ketu",
            Graha.VENUS: "Venus", Graha.SUN: "Sun",
            Graha.MOON: "Moon",
        }
        actual = [reverse[p.lord] for p in antardashas]
        assert actual == expected

    def test_contiguous(self, antardashas) -> None:
        for i in range(len(antardashas) - 1):
            assert antardashas[i].end_date == antardashas[i + 1].start_date


class TestAntardashaDurations:
    def test_sum_equals_mahadasha_duration(self, antardashas, mars_mahadasha) -> None:
        total = sum(p.duration_years for p in antardashas)
        assert total == pytest.approx(mars_mahadasha.duration_years, abs=1e-6)

    def test_mars_antardasha_duration(self, antardashas) -> None:
        mars_ad = antardashas[0]
        expected = 1.1977 * (7.0 / 120.0)
        assert mars_ad.duration_years == pytest.approx(expected, abs=0.001)

    def test_rahu_antardasha_duration(self, antardashas) -> None:
        rahu_ad = antardashas[1]
        expected = 1.1977 * (18.0 / 120.0)
        assert rahu_ad.duration_years == pytest.approx(expected, abs=0.001)

    def test_venus_antardasha_longest(self, antardashas) -> None:
        """Venus has 20 years, so its Antardasha is the longest."""
        durations = {p.lord: p.duration_years for p in antardashas}
        assert durations[Graha.VENUS] > durations[Graha.RAHU]
        assert durations[Graha.VENUS] > durations[Graha.JUPITER]
        assert durations[Graha.VENUS] > durations[Graha.MARS]
        assert durations[Graha.VENUS] > durations[Graha.SUN]


class TestAntardashaDates:
    def test_first_starts_at_mahadasha_start(self, antardashas, mars_mahadasha) -> None:
        assert antardashas[0].start_date == mars_mahadasha.start_date

    def test_last_ends_at_mahadasha_end(self, antardashas, mars_mahadasha) -> None:
        diff = abs((antardashas[-1].end_date - mars_mahadasha.end_date).total_seconds())

        assert diff < 1.0, f"Antardasha end differs from Mahadasha end by {diff}s"

    def test_dates_chronological(self, antardashas) -> None:
        for i in range(len(antardashas) - 1):
            assert antardashas[i].start_date < antardashas[i].end_date
            assert antardashas[i].end_date <= antardashas[i + 1].start_date


class TestBalanceFlag:
    def test_first_antardasha_is_balance(self, antardashas) -> None:
        assert antardashas[0].is_balance is True

    def test_subsequent_not_balance(self, antardashas) -> None:
        for period in antardashas[1:]:
            assert period.is_balance is False

    def test_full_mahadasha_antardashas_not_balance(self, balance) -> None:
        """For a full Mahadasha (not balance), all Antardashas are non-balance."""
        from app.domain.dasha.vimshottari import build_mahadasha_sequence
        seq = build_mahadasha_sequence(BIRTH, balance, cycles=1)
        full_md = seq[1]  # Rahu full Mahadasha
        assert full_md.is_balance is False
        ads = build_antardasha_sequence(full_md)
        for ad in ads:
            assert ad.is_balance is False


class TestRahuMahadashaAntardashas:
    def test_rahu_mahadasha_has_nine_antardashas(self, balance) -> None:
        from app.domain.dasha.vimshottari import (
            build_mahadasha_sequence,
            build_antardasha_sequence,
        )
        seq = build_mahadasha_sequence(BIRTH, balance, cycles=1)
        rahu_md = seq[1]
        ads = build_antardasha_sequence(rahu_md)
        assert len(ads) == 9
        assert ads[0].lord == Graha.RAHU

    def test_rahu_mahadasha_sum_equals_18_years(self, balance) -> None:
        from app.domain.dasha.vimshottari import (
            build_mahadasha_sequence,
            build_antardasha_sequence,
        )
        seq = build_mahadasha_sequence(BIRTH, balance, cycles=1)
        rahu_md = seq[1]
        ads = build_antardasha_sequence(rahu_md)
        total = sum(p.duration_years for p in ads)
        assert total == pytest.approx(18.0, abs=1e-6)