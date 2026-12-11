"""Tests for historical/future transit summary."""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import configure_ephemeris_path
from app.domain.transits.cache import TransitCache
from app.domain.transits.historical import (
    HistoricalTransitDay,
    build_historical_summary,
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


START = datetime(2025, 1, 1, tzinfo=UTC)
END = datetime(2025, 1, 5, tzinfo=UTC)
NATAL_ASC_SIGN = 3  # Cancer


class TestHistoricalSummary:
    def test_five_days_with_step_1(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN, step_days=1)
        assert len(days) == 5

    def test_two_days_with_step_2(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN, step_days=2)
        assert len(days) == 3  # Jan 1, 3, 5

    def test_each_day_has_nine_signs(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN)
        for day in days:
            assert len(day.signs) == 9

    def test_each_day_has_nine_houses(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN)
        for day in days:
            assert len(day.houses) == 9

    def test_each_day_has_nine_retrogrades(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN)
        for day in days:
            assert len(day.retrogrades) == 9

    def test_signs_in_range(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN)
        for day in days:
            for sign in day.signs.values():
                assert 0 <= sign < 12

    def test_houses_in_range(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN)
        for day in days:
            for house in day.houses.values():
                assert 1 <= house <= 12

    def test_dates_chronological(self) -> None:
        days = build_historical_summary(START, END, NATAL_ASC_SIGN)
        for i in range(len(days) - 1):
            assert days[i].date < days[i + 1].date

    def test_with_cache(self) -> None:
        cache = TransitCache()
        days = build_historical_summary(
            START, END, NATAL_ASC_SIGN, step_days=1, cache=cache
        )
        assert len(days) == 5
        # Second run should hit the cache
        days2 = build_historical_summary(
            START, END, NATAL_ASC_SIGN, step_days=1, cache=cache
        )
        assert len(days2) == 5
        assert cache.stats()["hits"] >= 5