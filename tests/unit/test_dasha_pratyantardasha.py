"""Tests for Pratyantardasha sequence construction.

Test profile: Mars Mahadasha balance 1.1977 years.
Mars Antardasha duration: 1.1977 × (7/120) = 0.0699 years = ~25.5 days.
Pratyantardasha durations within Mars Antardasha:
- Mars:    0.0699 × (7/120)  = 0.00408 years = ~1.49 days
- Rahu:    0.0699 × (18/120) = 0.01049 years = ~3.83 days
- Jupiter: 0.0699 × (16/120) = 0.00932 years = ~3.40 days
- Saturn:  0.0699 × (19/120) = 0.01107 years = ~4.04 days
- Mercury: 0.0699 × (17/120) = 0.00991 years = ~3.62 days
- Ketu:    0.0699 × (7/120)  = 0.00408 years = ~1.49 days
- Venus:   0.0699 × (20/120) = 0.01165 years = ~4.25 days
- Sun:     0.0699 × (6/120)  = 0.00349 years = ~1.28 days
- Moon:    0.0699 × (10/120) = 0.00583 years = ~2.13 days
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.dasha.vimshottari import (
    DASHA_YEAR_DAYS,
    VIMSHOTTARI_YEARS,
    AntardashaPeriod,
    MahadashaPeriod,
    PratyantardashaPeriod,
    build_antardasha_sequence,
    build_mahadasha_sequence,
    build_pratyantardasha_sequence,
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
    seq = build_mahadasha_sequence(BIRTH, balance, cycles=1)
    return seq[0]


@pytest.fixture
def mars_antardasha(mars_mahadasha) -> AntardashaPeriod:
    ads = build_antardasha_sequence(mars_mahadasha)
    return ads[0]  # Mars Antardasha


@pytest.fixture
def pratyantardashas(mars_antardasha) -> list[PratyantardashaPeriod]:
    return build_pratyantardasha_sequence(mars_antardasha)


class TestPratyantardashaCount:
    def test_nine_pratyantardashas_per_antardasha(self, pratyantardashas) -> None:
        assert len(pratyantardashas) == 9

    def test_all_pratyantardashas_belong_to_mars_antardasha(
        self, pratyantardashas
    ) -> None:
        for period in pratyantardashas:
            assert period.antardasha_lord == Graha.MARS
            assert period.mahadasha_lord == Graha.MARS


class TestPratyantardashaOrder:
    def test_starts_with_mars(self, pratyantardashas) -> None:
        assert pratyantardashas[0].lord == Graha.MARS

    def test_follows_vimshottari_sequence_from_mars(
        self, pratyantardashas
    ) -> None:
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
        actual = [reverse[p.lord] for p in pratyantardashas]
        assert actual == expected

    def test_contiguous(self, pratyantardashas) -> None:
        for i in range(len(pratyantardashas) - 1):
            assert pratyantardashas[i].end_date == pratyantardashas[i + 1].start_date


class TestPratyantardashaDurations:
    def test_sum_equals_antardasha_duration(
        self, pratyantardashas, mars_antardasha
    ) -> None:
        total = sum(p.duration_years for p in pratyantardashas)
        assert total == pytest.approx(mars_antardasha.duration_years, abs=1e-9)

    def test_mars_pratyantardasha_duration(self, pratyantardashas) -> None:
        mars_pd = pratyantardashas[0]
        expected = 0.0699 * (7.0 / 120.0)
        assert mars_pd.duration_years == pytest.approx(expected, abs=1e-5)

    def test_rahu_pratyantardasha_duration(self, pratyantardashas) -> None:
        rahu_pd = pratyantardashas[1]
        expected = 0.0699 * (18.0 / 120.0)
        assert rahu_pd.duration_years == pytest.approx(expected, abs=1e-5)

    def test_venus_pratyantardasha_longest(self, pratyantardashas) -> None:
        """Venus has 20 years, so its Pratyantardasha is the longest."""
        durations = {p.lord: p.duration_years for p in pratyantardashas}
        assert durations[Graha.VENUS] > durations[Graha.RAHU]
        assert durations[Graha.VENUS] > durations[Graha.JUPITER]
        assert durations[Graha.VENUS] > durations[Graha.MARS]


class TestPratyantardashaDates:
    def test_first_starts_at_antardasha_start(
        self, pratyantardashas, mars_antardasha
    ) -> None:
        assert pratyantardashas[0].start_date == mars_antardasha.start_date

    def test_last_ends_at_antardasha_end(
        self, pratyantardashas, mars_antardasha
    ) -> None:
        diff_seconds = abs(
            (pratyantardashas[-1].end_date - mars_antardasha.end_date).total_seconds()
        )
        assert diff_seconds < 1.0

    def test_dates_chronological(self, pratyantardashas) -> None:
        for i in range(len(pratyantardashas) - 1):
            assert pratyantardashas[i].start_date < pratyantardashas[i].end_date
            assert pratyantardashas[i].end_date <= pratyantardashas[i + 1].start_date


class TestDifferentAntardasha:
    def test_rahu_antardasha_pratyantardashas(self, mars_mahadasha) -> None:
        """Pratyantardashas of the Rahu Antardasha within Mars Mahadasha."""
        ads = build_antardasha_sequence(mars_mahadasha)
        rahu_ad = ads[1]  # Rahu Antardasha
        pds = build_pratyantardasha_sequence(rahu_ad)

        assert len(pds) == 9
        assert pds[0].lord == Graha.RAHU
        assert pds[0].antardasha_lord == Graha.RAHU
        assert pds[0].mahadasha_lord == Graha.MARS

        total = sum(p.duration_years for p in pds)
        assert total == pytest.approx(rahu_ad.duration_years, abs=1e-9)