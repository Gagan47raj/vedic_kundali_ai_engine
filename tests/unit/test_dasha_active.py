"""Tests for active Dasha lookup at a specific datetime."""

from datetime import UTC, datetime

import pytest

from app.domain.dasha.vimshottari import (
    MahadashaNode,
    find_active_dasha_at,
    find_mahadasha_at,
    build_dasha_tree,
    calculate_balance,
)
from app.domain.ephemeris.types import Graha


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
MOON_LON = 304.384765


@pytest.fixture
def tree() -> list[MahadashaNode]:
    return build_dasha_tree(BIRTH, MOON_LON, cycles=1)


class TestActiveAtBirth:
    def test_at_birth_starts_with_mars(self, tree) -> None:
        active = find_active_dasha_at(tree, BIRTH)
        assert active is not None
        assert active.mahadasha.lord == Graha.MARS
        assert active.antardasha.lord == Graha.MARS
        assert active.pratyantardasha.lord == Graha.MARS

    def test_birth_is_balance(self, tree) -> None:
        active = find_active_dasha_at(tree, BIRTH)
        assert active.mahadasha.is_balance is True
        assert active.antardasha.is_balance is True


class TestActiveAtKnownDates:
    def test_2025_jupiter_mahadasha(self, tree) -> None:
        """At 2025-06-15, the active Mahadasha should be Jupiter."""
        target = datetime(2025, 6, 15, 12, 0, 0, tzinfo=UTC)
        active = find_active_dasha_at(tree, target)
        assert active is not None
        assert active.mahadasha.lord == Graha.JUPITER

    def test_2010_rahu_mahadasha(self, tree) -> None:
        """At 2010-01-01, the active Mahadasha should be Rahu."""
        target = datetime(2010, 1, 1, 12, 0, 0, tzinfo=UTC)
        active = find_active_dasha_at(tree, target)
        assert active is not None
        assert active.mahadasha.lord == Graha.RAHU

    def test_2000_mars_mahadasha(self, tree) -> None:
        """At 2000-01-01, still in Mars balance Mahadasha."""
        target = datetime(2000, 1, 1, 12, 0, 0, tzinfo=UTC)
        active = find_active_dasha_at(tree, target)
        assert active is not None
        assert active.mahadasha.lord == Graha.MARS


class TestActiveOutsideRange:
    def test_before_birth_returns_none(self, tree) -> None:
        before = datetime(1990, 1, 1, tzinfo=UTC)
        assert find_active_dasha_at(tree, before) is None

    def test_after_tree_returns_none(self, tree) -> None:
        after = datetime(2200, 1, 1, tzinfo=UTC)
        assert find_active_dasha_at(tree, after) is None


class TestBoundaryConvention:
    def test_exact_start_belongs_to_period(self, tree) -> None:
        """At the exact start of the first Mahadasha, it is active."""
        active = find_active_dasha_at(tree, BIRTH)
        assert active is not None
        assert active.mahadasha.lord == Graha.MARS

    def test_exact_end_belongs_to_next(self, tree) -> None:
        """At the exact end of Mars Mahadasha, Rahu starts."""
        mars_end = tree[0].period.end_date
        active = find_active_dasha_at(tree, mars_end)
        assert active is not None
        # At Mars end, Rahu begins (half-open interval [start, end))
        assert active.mahadasha.lord == Graha.RAHU


class TestFindMahadasha:
    def test_find_mahadasha_at_birth(self, tree) -> None:
        md = find_mahadasha_at(tree, BIRTH)
        assert md is not None
        assert md.lord == Graha.MARS

    def test_find_mahadasha_2025(self, tree) -> None:
        md = find_mahadasha_at(tree, datetime(2025, 6, 15, tzinfo=UTC))
        assert md is not None
        assert md.lord == Graha.JUPITER

    def test_find_mahadasha_outside(self, tree) -> None:
        assert find_mahadasha_at(tree, datetime(1900, 1, 1, tzinfo=UTC)) is None