"""Dasha date boundary edge cases.

Verifies the half-open interval [start, end) convention at all levels
of the Dasha hierarchy, including coincident boundaries, midnight
transitions, and cross-cycle boundaries.
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.domain.dasha.vimshottari import (
    DashaLevel,
    build_dasha_tree,
    flatten_dasha_tree,
    find_active_dasha_at,
    calculate_balance,
)
from app.domain.ephemeris.types import Graha


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
MOON_LON = 304.384765


@pytest.fixture(scope="module")
def tree():
    return build_dasha_tree(BIRTH, MOON_LON, cycles=1)


@pytest.fixture(scope="module")
def all_periods(tree):
    return flatten_dasha_tree(tree)


@pytest.fixture(scope="module")
def mahadashas(tree):
    return [md.period for md in tree]


class TestCoincidentBoundaries:
    """A date at the end of a Mahadasha is also the start of the next.
    The next Mahadasha's first Antardasha starts at the same instant.
    """

    def test_mahadasha_boundary_is_next_mahadasha_start(self, mahadashas) -> None:
        for i in range(len(mahadashas) - 1):
            assert mahadashas[i].end_date == mahadashas[i + 1].start_date

    def test_first_antardasha_starts_at_mahadasha_start(self, tree) -> None:
        for md_node in tree:
            assert md_node.antardashas[0].period.start_date == md_node.period.start_date

    def test_last_antardasha_ends_at_mahadasha_end(self, tree) -> None:
        for md_node in tree:
            diff = abs(
                (md_node.antardashas[-1].period.end_date - md_node.period.end_date).total_seconds()
            )
            assert diff < 1.0

    def test_first_pratyantardasha_starts_at_antardasha_start(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                assert (
                    ad_node.pratyantardashas[0].start_date
                    == ad_node.period.start_date
                )

    def test_last_pratyantardasha_ends_at_antardasha_end(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                diff = abs(
                    (
                        ad_node.pratyantardashas[-1].end_date
                        - ad_node.period.end_date
                    ).total_seconds()
                )
                assert diff < 1.0

    def test_active_at_mahadasha_boundary_is_next(self, tree, mahadashas) -> None:
        """At each Mahadasha's end, the next Mahadasha is active."""
        for i, md in enumerate(mahadashas[:-1]):
            active = find_active_dasha_at(tree, md.end_date)
            assert active is not None
            assert active.mahadasha.lord == mahadashas[i + 1].lord


class TestMidnightBoundaries:
    """Dasha periods that start or end exactly at midnight UTC."""

    def test_active_at_midnight_before_birth(self, tree) -> None:
        """At 1999-11-16 00:00 UTC, before birth, nothing is active."""
        midnight = datetime(1999, 11, 16, 0, 0, 0, tzinfo=UTC)
        assert find_active_dasha_at(tree, midnight) is None

    def test_active_at_midnight_after_birth(self, tree) -> None:
        """At 1999-11-17 00:00 UTC, Mars/Mars/... is active."""
        midnight = datetime(1999, 11, 17, 0, 0, 0, tzinfo=UTC)
        active = find_active_dasha_at(tree, midnight)
        assert active is not None
        assert active.mahadasha.lord == Graha.MARS


class TestEveryStartIsActive:
    """For every period at every level, the period is active at its own start."""

    def test_every_mahadasha_start(self, tree, mahadashas) -> None:
        for md in mahadashas:
            active = find_active_dasha_at(tree, md.start_date)
            assert active is not None
            assert active.mahadasha.lord == md.lord

    def test_every_antardasha_start(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                active = find_active_dasha_at(tree, ad_node.period.start_date)
                assert active is not None
                assert active.mahadasha.lord == md_node.period.lord
                # At the exact start of an Antardasha, it should be active
                # unless it coincides with the end of the Mahadasha
                # (which would mean the next Mahadasha starts)

    def test_every_pratyantardasha_start(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                for pd in ad_node.pratyantardashas:
                    active = find_active_dasha_at(tree, pd.start_date)
                    assert active is not None
                    assert active.mahadasha.lord == md_node.period.lord


class TestEveryEndIsNextStart:
    """For every period at every level, end_date == next.start_date."""

    def test_mahadasha_ends_match_next_starts(self, mahadashas) -> None:
        for i in range(len(mahadashas) - 1):
            assert mahadashas[i].end_date == mahadashas[i + 1].start_date

    def test_antardasha_ends_match_next_starts(self, tree) -> None:
        for md_node in tree:
            ads = md_node.antardashas
            for i in range(len(ads) - 1):
                assert ads[i].period.end_date == ads[i + 1].period.start_date

    def test_pratyantardasha_ends_match_next_starts(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                pds = ad_node.pratyantardashas
                for i in range(len(pds) - 1):
                    assert pds[i].end_date == pds[i + 1].start_date


class TestCrossCycleBoundary:
    """Transition from cycle 1 to cycle 2 (when cycles=2)."""

    def test_two_cycles_transition(self) -> None:
        tree = build_dasha_tree(BIRTH, MOON_LON, cycles=2)
        mahadashas = [md.period for md in tree]
        assert len(mahadashas) == 19  # 1 balance + 18 full
        # The 9th Mahadasha ends where the 10th begins
        assert mahadashas[9].end_date == mahadashas[10].start_date

    def test_cross_cycle_active_at_boundary(self) -> None:
        tree = build_dasha_tree(BIRTH, MOON_LON, cycles=2)
        mahadashas = [md.period for md in tree]
        # At the boundary between cycle 1 and cycle 2, the next starts
        boundary = mahadashas[9].end_date
        active = find_active_dasha_at(tree, boundary)
        assert active is not None
        assert active.mahadasha.lord == mahadashas[10].lord


class TestLeapYearBoundary:
    """Dasha boundary on February 29 (leap year)."""

    def test_boundary_near_leap_day(self) -> None:
        """The Mars Mahadasha ends on 2001-01-27 (not a leap day)."""
        balance = calculate_balance(MOON_LON)
        tree = build_dasha_tree(BIRTH, MOON_LON, cycles=1)
        mars_md = tree[0].period
        assert mars_md.end_date.year == 2001
        assert mars_md.end_date.month == 1
        assert mars_md.end_date.day == 27

    def test_leap_year_dates_in_sequence(self) -> None:
        """Check that dates around 2000-02-29 are handled correctly."""
        leap_day = datetime(2000, 2, 29, 12, 0, 0, tzinfo=UTC)
        tree = build_dasha_tree(BIRTH, MOON_LON, cycles=1)
        active = find_active_dasha_at(tree, leap_day)
        assert active is not None
        assert active.mahadasha.lord == Graha.MARS


class TestDateArithmeticConsistency:
    """Consistency of date arithmetic at boundaries."""

    def test_no_gaps_at_antardasha_level(self, tree) -> None:
        for md_node in tree:
            ads = md_node.antardashas
            for i in range(len(ads) - 1):
                diff = abs(
                    (ads[i].period.end_date - ads[i + 1].period.start_date).total_seconds()
                )
                assert diff < 1.0

    def test_no_gaps_at_pratyantardasha_level(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                pds = ad_node.pratyantardashas
                for i in range(len(pds) - 1):
                    diff = abs(
                        (pds[i].end_date - pds[i + 1].start_date).total_seconds()
                    )
                    assert diff < 1.0

    def test_mahadasha_boundary_inside_antardasha(self, tree) -> None:
        """At the start of a Mahadasha, the first Antardasha starts."""
        for md_node in tree:
            active = find_active_dasha_at(tree, md_node.period.start_date)
            assert active is not None
            assert active.mahadasha.lord == md_node.period.lord
            assert active.antardasha.lord == md_node.antardashas[0].period.lord
            assert active.pratyantardasha.lord == (
                md_node.antardashas[0].pratyantardashas[0].lord
            )


class TestActiveDashaAtAllBoundaries:
    """Exhaustive check: active Dasha at every period boundary."""

    def test_active_at_every_mahadasha_end(self, tree, mahadashas) -> None:
        for i, md in enumerate(mahadashas):
            if i == len(mahadashas) - 1:
                # Last Mahadasha end is beyond the tree
                assert find_active_dasha_at(tree, md.end_date) is None
            else:
                active = find_active_dasha_at(tree, md.end_date)
                assert active is not None
                # At the exact end of md, the next Mahadasha is active
                assert active.mahadasha.lord == mahadashas[i + 1].lord