"""Full Dasha validation against a golden snapshot.

This test validates the complete Dasha timeline for the test profile
against a pinned reference. If it fails, either the engine changed
or the reference is wrong. Investigate before regenerating.

Regeneration: python -m scripts.regenerate_dasha_golden
"""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.domain.dasha.vimshottari import (
    DASHA_YEAR_DAYS,
    build_dasha_tree,
    build_mahadasha_sequence,
    calculate_balance,
    find_active_dasha_at,
)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)
MOON_LON = 304.384765

GOLDEN_PATH = (
    Path(__file__).resolve().parent.parent
    / "fixtures"
    / "dasha_golden.json"
)


@pytest.fixture(scope="module")
def golden() -> dict:
    if not GOLDEN_PATH.exists():
        pytest.skip(
            f"Golden Dasha snapshot not found at {GOLDEN_PATH}. "
            "Run: python -m scripts.regenerate_dasha_golden"
        )
    return json.loads(GOLDEN_PATH.read_text())


@pytest.fixture(scope="module")
def balance():
    return calculate_balance(MOON_LON)


@pytest.fixture(scope="module")
def mahadashas(balance):
    return build_mahadasha_sequence(BIRTH, balance, cycles=1)


@pytest.fixture(scope="module")
def tree():
    return build_dasha_tree(BIRTH, MOON_LON, cycles=1)


class TestDashaBalanceGolden:
    def test_nakshatra(self, golden: dict, balance) -> None:
        assert balance.nakshatra_name == golden["dasha_balance"]["nakshatra_name"]

    def test_lord(self, golden: dict, balance) -> None:
        assert balance.nakshatra_lord.name == golden["dasha_balance"]["nakshatra_lord"]

    def test_balance_years(self, golden: dict, balance) -> None:
        assert balance.balance_years == pytest.approx(
            golden["dasha_balance"]["balance_years"], abs=1e-6
        )

    def test_balance_days(self, golden: dict, balance) -> None:
        assert balance.balance_days == pytest.approx(
            golden["dasha_balance"]["balance_days"], abs=0.01
        )


class TestMahadashaTimelineGolden:
    def test_count(self, golden: dict, mahadashas) -> None:
        assert len(mahadashas) == len(golden["mahadashas"])

    def test_lords_match(self, golden: dict, mahadashas) -> None:
        for i, md in enumerate(mahadashas):
            expected = golden["mahadashas"][i]
            assert md.lord.name == expected["lord"], (
                f"Mahadasha {i}: expected {expected['lord']}, got {md.lord.name}"
            )

    def test_durations_match(self, golden: dict, mahadashas) -> None:
        for i, md in enumerate(mahadashas):
            expected = golden["mahadashas"][i]
            assert md.duration_years == pytest.approx(
                expected["duration_years"], abs=1e-6
            ), f"Mahadasha {i} duration drifted"

    def test_start_dates_within_tolerance(
        self, golden: dict, mahadashas
    ) -> None:
        for i, md in enumerate(mahadashas):
            expected = datetime.fromisoformat(golden["mahadashas"][i]["start_date"])
            diff_seconds = abs((md.start_date - expected).total_seconds())
            assert diff_seconds < 1.0, (
                f"Mahadasha {i} start date drifted by {diff_seconds}s"
            )

    def test_end_dates_within_tolerance(
        self, golden: dict, mahadashas
    ) -> None:
        for i, md in enumerate(mahadashas):
            expected = datetime.fromisoformat(golden["mahadashas"][i]["end_date"])
            diff_seconds = abs((md.end_date - expected).total_seconds())
            assert diff_seconds < 1.0, (
                f"Mahadasha {i} end date drifted by {diff_seconds}s"
            )

    def test_balance_flags_match(self, golden: dict, mahadashas) -> None:
        for i, md in enumerate(mahadashas):
            expected = golden["mahadashas"][i]["is_balance"]
            assert md.is_balance == expected, (
                f"Mahadasha {i} balance flag drifted"
            )


class TestAntardashaCounts:
    def test_total_antardashas(self, golden: dict, tree) -> None:
        total = sum(len(md.antardashas) for md in tree)
        assert total == golden["total_antardashas"]

    def test_total_pratyantardashas(self, golden: dict, tree) -> None:
        total = sum(
            len(ad.pratyantardashas)
            for md in tree
            for ad in md.antardashas
        )
        assert total == golden["total_pratyantardashas"]


class TestBoundaryValidation:
    def test_birth_is_start_of_first_mahadasha(self, mahadashas) -> None:
        assert mahadashas[0].start_date == BIRTH

    def test_birth_is_active_mars(self, tree) -> None:
        active = find_active_dasha_at(tree, BIRTH)
        assert active is not None
        assert active.mahadasha.lord.name == "MARS"
        assert active.mahadasha.is_balance is True

    def test_last_mahadasha_end_is_consistent(self, mahadashas, balance) -> None:
        """Final end date must equal birth + balance + 120 years."""
        expected_end = BIRTH + timedelta(
            days=(balance.balance_years + 120.0) * DASHA_YEAR_DAYS
        )
        diff_seconds = abs(
            (mahadashas[-1].end_date - expected_end).total_seconds()
        )
        assert diff_seconds < 1.0

    def test_no_gaps_between_mahadashas(self, mahadashas) -> None:
        for i in range(len(mahadashas) - 1):
            diff_seconds = abs(
                (
                    mahadashas[i].end_date - mahadashas[i + 1].start_date
                ).total_seconds()
            )
            assert diff_seconds < 1.0

    def test_mahadasha_boundaries_do_not_overlap(self, mahadashas) -> None:
        for i in range(len(mahadashas) - 1):
            assert mahadashas[i].end_date <= mahadashas[i + 1].start_date

    def test_active_at_every_mahadasha_start(self, mahadashas, tree) -> None:
        """At each Mahadasha's start, that Mahadasha is active."""
        for md in mahadashas:
            active = find_active_dasha_at(tree, md.start_date)
            assert active is not None
            assert active.mahadasha.lord == md.lord

    def test_active_at_every_mahadasha_end(self, mahadashas, tree) -> None:
        """At each Mahadasha's end, the next Mahadasha is active (except the last)."""
        for i, md in enumerate(mahadashas[:-1]):
            active = find_active_dasha_at(tree, md.end_date)
            assert active is not None
            assert active.mahadasha.lord == mahadashas[i + 1].lord


class TestDateArithmeticInvariants:
    def test_sum_of_durations_equals_total_span(self, mahadashas) -> None:
        total_years = sum(md.duration_years for md in mahadashas)
        span_days = (
            mahadashas[-1].end_date - mahadashas[0].start_date
        ).total_seconds() / 86400.0
        assert span_days == pytest.approx(
            total_years * DASHA_YEAR_DAYS, abs=1.0
        )

    def test_each_mahadasha_duration_positive(self, mahadashas) -> None:
        for md in mahadashas:
            assert md.duration_years > 0

    def test_all_dates_after_birth(self, mahadashas) -> None:
        for md in mahadashas:
            assert md.start_date >= BIRTH
            assert md.end_date > md.start_date

    def test_antardasha_dates_within_mahadasha(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                assert ad_node.period.start_date >= md_node.period.start_date
                diff = (
                    ad_node.period.end_date - md_node.period.end_date
                ).total_seconds()
                assert diff < 1.0

    def test_pratyantardasha_dates_within_antardasha(self, tree) -> None:
        for md_node in tree:
            for ad_node in md_node.antardashas:
                for pd in ad_node.pratyantardashas:
                    assert pd.start_date >= ad_node.period.start_date
                    diff = (
                        pd.end_date - ad_node.period.end_date
                    ).total_seconds()
                    assert diff < 1.0