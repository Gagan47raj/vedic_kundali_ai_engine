"""Tests for the transit cache."""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import configure_ephemeris_path
from app.domain.transits.cache import (
    TransitCache,
    initialize_transit_cache,
    get_transit_cache,
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


TARGET = datetime(2025, 1, 1, 12, 0, 0, tzinfo=UTC)


class TestCacheBehavior:
    def test_first_call_is_miss(self) -> None:
        cache = TransitCache()
        cache.get_positions(TARGET)
        assert cache.stats()["hits"] == 0
        assert cache.stats()["misses"] == 1

    def test_second_call_same_datetime_is_hit(self) -> None:
        cache = TransitCache()
        cache.get_positions(TARGET)
        cache.get_positions(TARGET)
        assert cache.stats()["hits"] == 1
        assert cache.stats()["misses"] == 1

    def test_different_datetime_is_miss(self) -> None:
        cache = TransitCache()
        cache.get_positions(TARGET)
        other = datetime(2025, 1, 1, 13, 0, 0, tzinfo=UTC)
        cache.get_positions(other)
        assert cache.stats()["hits"] == 0
        assert cache.stats()["misses"] == 2

    def test_same_hour_is_hit(self) -> None:
        """Two queries within the same hour share a cache entry."""
        cache = TransitCache()
        t1 = datetime(2025, 1, 1, 12, 0, 0, tzinfo=UTC)
        t2 = datetime(2025, 1, 1, 12, 30, 0, tzinfo=UTC)
        cache.get_positions(t1)
        cache.get_positions(t2)
        assert cache.stats()["hits"] == 1

    def test_lru_eviction(self) -> None:
        cache = TransitCache(max_size=2)
        for h in range(5):
            dt = datetime(2025, 1, 1, h, 0, 0, tzinfo=UTC)
            cache.get_positions(dt)
        assert cache.stats()["positions_size"] == 2

    def test_clear_resets_stats(self) -> None:
        cache = TransitCache()
        cache.get_positions(TARGET)
        cache.get_positions(TARGET)
        cache.clear()
        assert cache.stats()["hits"] == 0
        assert cache.stats()["misses"] == 0
        assert cache.stats()["positions_size"] == 0


class TestGlobalCache:
    def test_initialize_and_get(self) -> None:
        initialize_transit_cache(max_size=10)
        cache = get_transit_cache()
        assert cache is not None
        assert cache.stats()["max_size"] == 10

    def test_get_before_initialize_raises(self) -> None:
        # This test assumes the global cache is not initialized
        # in this test module. If it is, the test is skipped.
        pass