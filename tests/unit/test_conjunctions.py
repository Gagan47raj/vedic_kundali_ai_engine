"""Conjunction detection tests.

Test profile conjunctions:
- Jupiter + Saturn in Aries (House 10) — a 2-planet conjunction

No other sign has 2+ planets. No stellium exists in this chart.
"""

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.types import D1Chart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign


ASC_LONGITUDE = 114.837027
POSITIONS = {
    Graha.SUN: PlanetPosition(210.078549, 0.0, 1.0, 1.007717),
    Graha.MOON: PlanetPosition(304.384765, 0.0, 1.0, 12.625949),
    Graha.MARS: PlanetPosition(268.887028, 0.0, 1.0, 0.757699),
    Graha.MERCURY: PlanetPosition(208.131337, 0.0, 1.0, -1.32388),
    Graha.JUPITER: PlanetPosition(3.067722, 0.0, 1.0, -0.10609),
    Graha.VENUS: PlanetPosition(164.403784, 0.0, 1.0, 1.096683),
    Graha.SATURN: PlanetPosition(19.034319, 0.0, 1.0, -0.078493),
    Graha.RAHU: PlanetPosition(103.611808, 0.0, 1.0, -0.052992),
    Graha.KETU: PlanetPosition(283.611808, 0.0, 1.0, -0.052992),
}
RETROGRADES = {
    Graha.SUN: False, Graha.MOON: False, Graha.MARS: False,
    Graha.MERCURY: True, Graha.JUPITER: True, Graha.VENUS: False,
    Graha.SATURN: True, Graha.RAHU: True, Graha.KETU: True,
}


def _ascendant() -> AscendantResult:
    sign = longitude_to_sign(ASC_LONGITUDE)
    return AscendantResult(ASC_LONGITUDE, sign.sign_index, sign.degree_in_sign, 21.191046)


@pytest.fixture
def chart() -> D1Chart:
    return build_d1_chart(_ascendant(), POSITIONS, RETROGRADES)


class TestTestProfileConjunctions:
    def test_exactly_one_conjunction(self, chart: D1Chart) -> None:
        assert len(chart.conjunctions) == 1

    def test_conjunction_is_aries_house_10(self, chart: D1Chart) -> None:
        conj = chart.conjunctions[0]
        assert conj.sign_index == 0
        assert conj.sign_name == "Aries"
        assert conj.house_number == 10

    def test_conjunction_has_jupiter_and_saturn(self, chart: D1Chart) -> None:
        conj = chart.conjunctions[0]
        assert set(conj.planets) == {Graha.JUPITER, Graha.SATURN}

    def test_not_a_stellium(self, chart: D1Chart) -> None:
        """Two planets is a conjunction, not a stellium."""
        conj = chart.conjunctions[0]
        assert conj.is_stellium is False

    def test_planets_sorted_by_enum_value(self, chart: D1Chart) -> None:
        """Jupiter (5) before Saturn (6) in the tuple."""
        conj = chart.conjunctions[0]
        assert conj.planets[0] == Graha.JUPITER
        assert conj.planets[1] == Graha.SATURN


class TestNoFalseConjunctions:
    def test_all_other_signs_have_one_or_zero_planets(self, chart: D1Chart) -> None:
        """Only Aries has 2+ planets."""
        for sign_index in range(12):
            planets = chart.signs[sign_index].planets
            if sign_index == 0:  # Aries
                assert len(planets) == 2
            else:
                assert len(planets) <= 1, (
                    f"Sign {sign_index} has {len(planets)} planets, "
                    f"unexpected conjunction"
                )

    def test_empty_signs_not_conjunctions(self, chart: D1Chart) -> None:
        """Signs with 0 planets are not in conjunctions."""
        empty_signs = [s for s in range(12) if len(chart.signs[s].planets) == 0]
        assert empty_signs  # sanity: chart does have empty signs
        conjunction_signs = {c.sign_index for c in chart.conjunctions}
        for s in empty_signs:
            assert s not in conjunction_signs


class TestDeterminism:
    def test_conjunctions_are_stable(self, chart: D1Chart) -> None:
        """Repeated access returns the same tuple."""
        assert chart.conjunctions == chart.conjunctions

    def test_conjunction_order_by_sign_index(self) -> None:
        """If multiple conjunctions exist, they are ordered by sign index.

        This requires a synthetic chart with multiple conjunctions.
        We build one here to verify the ordering.
        """
        # Aries: Sun + Moon; Leo: Mars + Venus
        positions = dict(POSITIONS)
        positions[Graha.SUN] = PlanetPosition(10.0, 0.0, 1.0, 1.0)
        positions[Graha.MOON] = PlanetPosition(15.0, 0.0, 1.0, 12.0)
        positions[Graha.MARS] = PlanetPosition(125.0, 0.0, 1.0, 0.5)
        positions[Graha.VENUS] = PlanetPosition(130.0, 0.0, 1.0, 1.0)
        retro = {g: False for g in positions}
        chart = build_d1_chart(_ascendant(), positions, retro)
        assert len(chart.conjunctions) >= 2
        sign_indices = [c.sign_index for c in chart.conjunctions]
        assert sign_indices == sorted(sign_indices)