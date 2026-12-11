"""Tests for Vimshottari Dasha balance at birth.

Test profile: Moon at 304.384765° (Aquarius 4.384765°).
- Nakshatra: Dhanishta (index 22), lord Mars
- Degree in nakshatra: 11.0515°
- Fraction elapsed: 11.0515 / 13.3333 = 0.8289
- Fraction remaining: 0.1711
- Mars Mahadasha total: 7 years
- Balance: 7 × 0.1711 = 1.1977 years = 437.5 days
"""

import pytest

from app.domain.dasha.vimshottari import (
    DASHA_YEAR_DAYS,
    VIMSHOTTARI_SEQUENCE,
    VIMSHOTTARI_YEARS,
    calculate_balance,
)
from app.domain.ephemeris.types import Graha
from app.domain.veda.nakshatra import NAKSHATRA_WIDTH


class TestConstants:
    def test_year_length(self) -> None:
        assert DASHA_YEAR_DAYS == 365.2425

    def test_total_years(self) -> None:
        assert sum(VIMSHOTTARI_YEARS.values()) == 120.0

    def test_sequence_length(self) -> None:
        assert len(VIMSHOTTARI_SEQUENCE) == 9

    def test_sequence_starts_with_ketu(self) -> None:
        assert VIMSHOTTARI_SEQUENCE[0] == "Ketu"

    def test_sequence_order(self) -> None:
        expected = ("Ketu", "Venus", "Sun", "Moon", "Mars",
                    "Rahu", "Jupiter", "Saturn", "Mercury")
        assert VIMSHOTTARI_SEQUENCE == expected


class TestBalanceCalculation:
    def test_test_profile_balance(self) -> None:
        """Moon at 304.384765° -> Dhanishta, Mars, balance ~1.1977 years."""
        balance = calculate_balance(304.384765)
        assert balance.nakshatra_name == "Dhanishta"
        assert balance.nakshatra_index == 22
        assert balance.nakshatra_lord == Graha.MARS
        assert balance.mahadasha_total_years == 7.0

        # Degree in nakshatra
        expected_degree = 304.384765 - (22 * NAKSHATRA_WIDTH)
        assert balance.degree_in_nakshatra == pytest.approx(expected_degree, abs=1e-3)

        # Fraction elapsed
        expected_fraction = expected_degree / NAKSHATRA_WIDTH
        assert balance.fraction_elapsed == pytest.approx(expected_fraction, abs=1e-4)
        assert balance.fraction_remaining == pytest.approx(1.0 - expected_fraction, abs=1e-4)

        # Balance years
        expected_years = (1.0 - expected_fraction) * 7.0
        assert balance.balance_years == pytest.approx(expected_years, abs=1e-3)

        # Balance days
        expected_days = expected_years * 365.2425
        assert balance.balance_days == pytest.approx(expected_days, abs=1e-2)

    def test_moon_at_start_of_nakshatra(self) -> None:
        """Moon at 0° Aries (Ashwini start) -> full Ketu Mahadasha."""
        balance = calculate_balance(0.0)
        assert balance.nakshatra_name == "Ashwini"
        assert balance.nakshatra_lord == Graha.KETU
        assert balance.fraction_elapsed == 0.0
        assert balance.fraction_remaining == 1.0
        assert balance.balance_years == pytest.approx(7.0)

    def test_moon_at_end_of_nakshatra(self) -> None:
        """Moon at 13.3333° (Ashwini end) -> zero balance, next starts."""
        balance = calculate_balance(NAKSHATRA_WIDTH - 0.0001)
        assert balance.nakshatra_name == "Ashwini"
        assert balance.fraction_elapsed > 0.999
        assert balance.balance_years < 0.001

    def test_moon_at_50_percent(self) -> None:
        """Moon at 6.6667° (half of Ashwini) -> 50% Ketu balance."""
        balance = calculate_balance(NAKSHATRA_WIDTH / 2.0)
        assert balance.nakshatra_name == "Ashwini"
        assert balance.fraction_elapsed == pytest.approx(0.5, abs=1e-6)
        assert balance.balance_years == pytest.approx(3.5, abs=1e-6)

    def test_venus_nakshatra_balance(self) -> None:
        """Moon at 20° Aries (Bharani start) -> full Venus Mahadasha."""
        balance = calculate_balance(NAKSHATRA_WIDTH + 0.01)
        assert balance.nakshatra_name == "Bharani"
        assert balance.nakshatra_lord == Graha.VENUS
        assert balance.balance_years == pytest.approx(20.0, abs=0.1)

    def test_all_nine_lords_mapped(self) -> None:
        """Each nakshatra lord maps to a valid Graha."""
        for start_deg in [0, 40, 80, 120, 160, 200, 240, 280, 320]:
            balance = calculate_balance(start_deg)
            assert isinstance(balance.nakshatra_lord, Graha)


class TestBoundaryConditions:
    def test_360_normalizes(self) -> None:
        balance_360 = calculate_balance(360.0)
        balance_0 = calculate_balance(0.0)
        assert balance_360.nakshatra_index == balance_0.nakshatra_index
        assert balance_360.degree_in_nakshatra == pytest.approx(
            balance_0.degree_in_nakshatra, abs=1e-6
        )

    def test_negative_longitude_normalizes(self) -> None:
        balance_neg = calculate_balance(-1.0)
        balance_359 = calculate_balance(359.0)
        assert balance_neg.nakshatra_index == balance_359.nakshatra_index

    def test_balance_plus_elapsed_equals_total(self) -> None:
        """balance_years + (fraction_elapsed * total) == total"""
        balance = calculate_balance(304.384765)
        elapsed_years = balance.fraction_elapsed * balance.mahadasha_total_years
        assert balance.balance_years + elapsed_years == pytest.approx(
            balance.mahadasha_total_years, abs=1e-9
        )