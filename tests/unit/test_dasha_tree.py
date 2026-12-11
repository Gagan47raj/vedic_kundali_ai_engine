"""Tests for the full Dasha tree structure."""

from datetime import UTC, datetime

import pytest

from app.domain.dasha.vimshottari import (
    AntardashaNode,
    MahadashaNode,
    build_dasha_tree,
    calculate_balance,
)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
MOON_LON = 304.384765


@pytest.fixture
def tree() -> list[MahadashaNode]:
    return build_dasha_tree(BIRTH, MOON_LON, cycles=1)


class TestTreeStructure:
    def test_ten_mahadashas(self, tree) -> None:
        """1 balance + 9 full = 10 Mahadashas."""
        assert len(tree) == 10

    def test_first_mahadasha_is_mars_balance(self, tree) -> None:
        first = tree[0]
        assert first.period.lord.name == "MARS"
        assert first.period.is_balance is True

    def test_each_mahadasha_has_nine_antardashas(self, tree) -> None:
        for md_node in tree:
            assert len(md_node.antardashas) == 9

    def test_each_antardasha_has_nine_pratyantardashas(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                assert len(ad_node.pratyantardashas) == 9

    def test_tree_nesting_is_consistent(self, tree) -> None:
        """Every Antardasha's mahadasha_lord must match its parent."""
        for md_node in tree:
            for ad_node in md_node.antardashas:
                assert ad_node.period.mahadasha_lord == md_node.period.lord


class TestTreeDates:
    def test_first_mahadasha_starts_at_birth(self, tree) -> None:
        assert tree[0].period.start_date == BIRTH

    def test_mahadashas_are_contiguous(self, tree) -> None:
        for i in range(len(tree) - 1):
            diff = abs(
                (tree[i].period.end_date - tree[i + 1].period.start_date).total_seconds()
            )
            assert diff < 1.0

    def test_antardashas_within_mahadasha_dates(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                assert ad_node.period.start_date >= md_node.period.start_date
                diff = (ad_node.period.end_date - md_node.period.end_date).total_seconds()
                assert diff < 1.0, (
                        f"Antardasha end exceeds Mahadasha end by {diff}s"
                    )

    def test_pratyantardashas_within_antardasha_dates(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                for pd in ad_node.pratyantardashas:
                    assert pd.start_date >= ad_node.period.start_date
                    diff = (pd.end_date - ad_node.period.end_date).total_seconds()
                    assert diff < 1.0, (
                        f"Pratyantardasha end exceeds Antardasha end by {diff}s"
                    )


class TestTreeDuration:
    def test_total_mahadasha_years(self, tree) -> None:
        """Balance + 120 years = ~121.1977 years."""
        total = sum(md.period.duration_years for md in tree)
        balance = calculate_balance(MOON_LON)
        expected = balance.balance_years + 120.0
        assert total == pytest.approx(expected, abs=1e-6)

    def test_antardasha_durations_sum_to_mahadasha(self, tree) -> None:
        for md_node in tree:
            total = sum(ad.period.duration_years for ad in md_node.antardashas)
            assert total == pytest.approx(md_node.period.duration_years, abs=1e-6)

    def test_pratyantardasha_durations_sum_to_antardasha(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                total = sum(pd.duration_years for pd in ad_node.pratyantardashas)
                assert total == pytest.approx(ad_node.period.duration_years, abs=1e-9)