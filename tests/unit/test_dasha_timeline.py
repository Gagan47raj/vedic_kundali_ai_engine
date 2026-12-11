"""Tests for the flat Dasha timeline."""

from datetime import UTC, datetime

import pytest

from app.domain.dasha.vimshottari import (
    DashaLevel,
    flatten_dasha_tree,
    build_dasha_tree,
    calculate_balance,
)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
MOON_LON = 304.384765


@pytest.fixture
def tree():
    return build_dasha_tree(BIRTH, MOON_LON, cycles=1)


class TestFlattenAll:
    def test_total_periods(self, tree) -> None:
        """10 Mahadashas + 90 Antardashas + 810 Pratyantardashas = 910."""
        periods = flatten_dasha_tree(tree)
        assert len(periods) == 910

    def test_first_period_is_mars_mahadasha(self, tree) -> None:
        periods = flatten_dasha_tree(tree)
        first = periods[0]
        assert first.level == DashaLevel.MAHADASHA
        assert first.lord.name == "MARS"
        assert first.is_balance is True

    def test_all_levels_present(self, tree) -> None:
        periods = flatten_dasha_tree(tree)
        levels = {p.level for p in periods}
        assert levels == {
            DashaLevel.MAHADASHA,
            DashaLevel.ANTARDASHA,
            DashaLevel.PRATYANTARDASHA,
        }

    def test_chronological_sorting(self, tree) -> None:
        periods = flatten_dasha_tree(tree)
        for i in range(len(periods) - 1):
            assert periods[i].start_date <= periods[i + 1].start_date


class TestFilterByLevel:
    def test_mahadasha_only(self, tree) -> None:
        periods = flatten_dasha_tree(tree, DashaLevel.MAHADASHA)
        assert len(periods) == 10
        for p in periods:
            assert p.level == DashaLevel.MAHADASHA

    def test_antardasha_only(self, tree) -> None:
        periods = flatten_dasha_tree(tree, DashaLevel.ANTARDASHA)
        assert len(periods) == 90
        for p in periods:
            assert p.level == DashaLevel.ANTARDASHA

    def test_pratyantardasha_only(self, tree) -> None:
        periods = flatten_dasha_tree(tree, DashaLevel.PRATYANTARDASHA)
        assert len(periods) == 810
        for p in periods:
            assert p.level == DashaLevel.PRATYANTARDASHA


class TestParentReferences:
    def test_mahadasha_has_no_parent(self, tree) -> None:
        periods = flatten_dasha_tree(tree, DashaLevel.MAHADASHA)
        for p in periods:
            assert p.parent_lord is None
            assert p.grandparent_lord is None

    def test_antardasha_has_parent(self, tree) -> None:
        periods = flatten_dasha_tree(tree, DashaLevel.ANTARDASHA)
        for p in periods:
            assert p.parent_lord is not None
            assert p.grandparent_lord is None

    def test_pratyantardasha_has_both_parents(self, tree) -> None:
        periods = flatten_dasha_tree(tree, DashaLevel.PRATYANTARDASHA)
        for p in periods:
            assert p.parent_lord is not None
            assert p.grandparent_lord is not None

    def test_mars_antardasha_parent_is_mars(self, tree) -> None:
        periods = flatten_dasha_tree(tree, DashaLevel.ANTARDASHA)
        mars_ads = [
            p for p in periods
            if p.lord.name == "MARS" and p.parent_lord.name == "MARS"
        ]
        assert len(mars_ads) == 2
        assert mars_ads[0].is_balance is True