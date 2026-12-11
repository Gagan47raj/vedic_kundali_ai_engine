"""Tests for Mahadasha sequence construction.

Test profile: birth 1999-11-16 18:00 UTC, Moon in Dhanishta (Mars).
- Mars balance: 1.1977 years
- Rahu: 18 years
- Jupiter: 16 years
- Saturn: 19 years
- Mercury: 17 years
- Ketu: 7 years
- Venus: 20 years
- Sun: 6 years
- Moon: 10 years
- Mars: 7 years
- ... (cycle continues)
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.dasha.vimshottari import (
    DASHA_YEAR_DAYS,
    VIMSHOTTARI_SEQUENCE,
    VIMSHOTTARI_YEARS,
    build_mahadasha_sequence,
    calculate_balance,
)
from app.domain.ephemeris.types import Graha


BIRTH = datetime(1999, 11, 16, 11, 30, 0, tzinfo=UTC)
MOON_LON = 304.384765  # Dhanishta 11.0515°


@pytest.fixture
def balance():
    return calculate_balance(MOON_LON)


@pytest.fixture
def sequence(balance):
    return build_mahadasha_sequence(BIRTH, balance, cycles=1)


class TestSequenceLength:
    def test_one_cycle_gives_ten_periods(self, sequence) -> None:
        """1 balance + 9 full = 10 periods."""
        assert len(sequence) == 10

    def test_two_cycles_gives_nineteen_periods(self, balance) -> None:
        """1 balance + 18 full = 19 periods."""
        seq = build_mahadasha_sequence(BIRTH, balance, cycles=2)
        assert len(seq) == 19

    def test_first_period_is_balance(self, sequence) -> None:
        assert sequence[0].is_balance is True
        assert sequence[0].lord == Graha.MARS

    def test_subsequent_periods_are_not_balance(self, sequence) -> None:
        for period in sequence[1:]:
            assert period.is_balance is False


class TestSequenceOrder:
    def test_sequence_follows_vimshottari_order(self, sequence) -> None:
        expected_order = [
            "Mars", "Rahu", "Jupiter", "Saturn", "Mercury",
            "Ketu", "Venus", "Sun", "Moon", "Mars",
        ]
        actual_order = []
        reverse = {
            Graha.MARS: "Mars", Graha.RAHU: "Rahu",
            Graha.JUPITER: "Jupiter", Graha.SATURN: "Saturn",
            Graha.MERCURY: "Mercury", Graha.KETU: "Ketu",
            Graha.VENUS: "Venus", Graha.SUN: "Sun",
            Graha.MOON: "Moon",
        }
        for period in sequence:
            actual_order.append(reverse[period.lord])
        assert actual_order == expected_order

    def test_contiguous_periods(self, sequence) -> None:
        """Each period's end_date must equal the next period's start_date."""
        for i in range(len(sequence) - 1):
            assert sequence[i].end_date == sequence[i + 1].start_date


class TestSequenceDurations:
    def test_mars_balance_duration(self, sequence, balance) -> None:
        assert sequence[0].duration_years == pytest.approx(
            balance.balance_years, abs=1e-6
        )

    def test_rahu_full_duration(self, sequence) -> None:
        assert sequence[1].duration_years == 18.0

    def test_jupiter_full_duration(self, sequence) -> None:
        assert sequence[2].duration_years == 16.0

    def test_saturn_full_duration(self, sequence) -> None:
        assert sequence[3].duration_years == 19.0

    def test_mercury_full_duration(self, sequence) -> None:
        assert sequence[4].duration_years == 17.0

    def test_total_sequence_duration_approx(self, sequence) -> None:
        """Balance Mars + 120 years of full Mahadashas."""
        total_years = sum(p.duration_years for p in sequence)
        expected = sequence[0].duration_years + 120.0
        assert total_years == pytest.approx(expected, abs=1e-6)


class TestSequenceDates:
    def test_first_period_starts_at_birth(self, sequence) -> None:
        assert sequence[0].start_date == BIRTH

    def test_mars_balance_ends_after_correct_days(self, sequence, balance) -> None:
        expected = BIRTH + timedelta(days=balance.balance_days)
        assert sequence[0].end_date == expected

    def test_rahu_starts_when_mars_ends(self, sequence) -> None:
        assert sequence[1].start_date == sequence[0].end_date

    def test_rahu_ends_18_years_later(self, sequence) -> None:
        rahu = sequence[1]
        expected = rahu.start_date + timedelta(days=18.0 * DASHA_YEAR_DAYS)
        assert rahu.end_date == expected

    def test_dates_are_chronological(self, sequence) -> None:
        for i in range(len(sequence) - 1):
            assert sequence[i].start_date < sequence[i].end_date
            assert sequence[i].end_date <= sequence[i + 1].start_date

    def test_no_gaps_between_periods(self, sequence) -> None:
        """Sum of period durations equals total time span."""
        total_days = sum(
            (p.end_date - p.start_date).total_seconds() for p in sequence
        )
        expected_days = (
            sequence[-1].end_date - sequence[0].start_date
        ).total_seconds()
        assert total_days == pytest.approx(expected_days, abs=1.0)


class TestBoundaryPeriods:
    def test_sequence_starts_with_mars_for_test_profile(self, sequence) -> None:
        assert sequence[0].lord == Graha.MARS

    def test_sequence_ends_with_mars_after_one_cycle(self, sequence) -> None:
        """After 9 full periods, the sequence wraps back to Mars."""
        assert sequence[-1].lord == Graha.MARS
        assert sequence[-1].is_balance is False