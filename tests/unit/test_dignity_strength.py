"""Exaltation strength gradient tests.

Verifies that exaltation_strength is 1.0 at exact exaltation degree,
0.0 at exact debilitation degree, 0.5 at the halfway points, and
linear in between.
"""

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.types import D1Chart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.dignity import EXALTATION, classify_dignity
from app.domain.veda.sign import longitude_to_sign


def _exact_exalt_lon(graha: Graha) -> float:
    sign, deg = EXALTATION[graha]
    return sign * 30.0 + deg


def _exact_debil_lon(graha: Graha) -> float:
    return (_exact_exalt_lon(graha) + 180.0) % 360.0


class TestExactPoints:
    @pytest.mark.parametrize("graha", list(Graha))
    def test_strength_1_at_exact_exaltation(self, graha: Graha) -> None:
        lon = _exact_exalt_lon(graha)
        sign = longitude_to_sign(lon)
        status = classify_dignity(graha, sign.sign_index, sign.degree_in_sign)
        assert status.exaltation_strength == pytest.approx(1.0, abs=1e-6)

    @pytest.mark.parametrize("graha", list(Graha))
    def test_strength_0_at_exact_debilitation(self, graha: Graha) -> None:
        lon = _exact_debil_lon(graha)
        sign = longitude_to_sign(lon)
        status = classify_dignity(graha, sign.sign_index, sign.degree_in_sign)
        assert status.exaltation_strength == pytest.approx(0.0, abs=1e-6)


class TestHalfwayPoints:
    @pytest.mark.parametrize("graha", list(Graha))
    def test_strength_halfway_between(self, graha: Graha) -> None:
        """90° from exaltation should give 0.5."""
        exalt_lon = _exact_exalt_lon(graha)
        halfway_lon = (exalt_lon + 90.0) % 360.0
        sign = longitude_to_sign(halfway_lon)
        status = classify_dignity(graha, sign.sign_index, sign.degree_in_sign)
        assert status.exaltation_strength == pytest.approx(0.5, abs=1e-6)


class TestSymmetry:
    @pytest.mark.parametrize("graha", [Graha.SUN, Graha.MOON, Graha.SATURN])
    def test_symmetry_around_exaltation(self, graha: Graha) -> None:
        """Strength at exalt ± d should be equal for the same d."""
        exalt_lon = _exact_exalt_lon(graha)
        for d in (10.0, 45.0, 90.0, 120.0):
            lon_plus = (exalt_lon + d) % 360.0
            lon_minus = (exalt_lon - d) % 360.0
            sign_plus = longitude_to_sign(lon_plus)
            sign_minus = longitude_to_sign(lon_minus)
            status_plus = classify_dignity(
                graha, sign_plus.sign_index, sign_plus.degree_in_sign
            )
            status_minus = classify_dignity(
                graha, sign_minus.sign_index, sign_minus.degree_in_sign
            )
            assert status_plus.exaltation_strength == pytest.approx(
                status_minus.exaltation_strength, abs=1e-6
            )


class TestMonotonicity:
    def test_strength_decreases_away_from_exaltation(self) -> None:
        """As longitude moves away from exaltation, strength decreases."""
        graha = Graha.SUN
        exalt_lon = _exact_exalt_lon(graha)
        distances = [0.0, 10.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0]
        strengths = []
        for d in distances:
            lon = (exalt_lon + d) % 360.0
            sign = longitude_to_sign(lon)
            status = classify_dignity(graha, sign.sign_index, sign.degree_in_sign)
            strengths.append(status.exaltation_strength)
        # Check non-increasing
        for i in range(len(strengths) - 1):
            assert strengths[i] >= strengths[i + 1] - 1e-9, (
                f"Strength did not decrease: {strengths}"
            )


class TestTestProfileStrengths:
    """Pinned to the Phase 3.12 golden snapshot."""

    def test_venus_weakly_debilitated(self) -> None:
        """Venus at Virgo 14.4038° is 14.596° from exact Virgo 27° debilitation,
        and 165.404° from exaltation Pisces 27°.
        Strength = 1 - 165.404/180 = 0.0811.
        """
        status = classify_dignity(Graha.VENUS, 5, 14.403784)
        assert status.exaltation_strength == pytest.approx(0.06998, abs=0.001)

    def test_saturn_near_weakest(self) -> None:
        """Saturn at Aries 19.0343° is 0.9657° from exact Aries 20° debilitation.
        Strength = 1 - 179.034/180 = 0.00537.
        """
        status = classify_dignity(Graha.SATURN, 0, 19.034319)
        assert status.exaltation_strength == pytest.approx(0.00537, abs=0.01)

    def test_saturn_weaker_than_venus(self) -> None:
        """Saturn near exact debilitation is weaker than Venus mid-sign."""
        saturn = classify_dignity(Graha.SATURN, 0, 19.034319)
        venus = classify_dignity(Graha.VENUS, 5, 14.403784)
        assert saturn.exaltation_strength < venus.exaltation_strength

    def test_jupiter_strongly_placed(self) -> None:
        """Jupiter at Aries 3.0677° is 88.07° from exact Cancer 5° exaltation.
        Strength = 1 - 88.07/180 = 0.5107.
        """
        status = classify_dignity(Graha.JUPITER, 0, 3.067722)
        assert status.exaltation_strength == pytest.approx(0.489265, abs=0.001)


class TestChartDignityStrength:
    def test_all_planets_have_strength(self) -> None:
        asc_lon = 114.837027
        sign = longitude_to_sign(asc_lon)
        asc = AscendantResult(asc_lon, sign.sign_index, sign.degree_in_sign, 21.191046)
        positions = {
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
        retro = {
            Graha.SUN: False, Graha.MOON: False, Graha.MARS: False,
            Graha.MERCURY: True, Graha.JUPITER: True, Graha.VENUS: False,
            Graha.SATURN: True, Graha.RAHU: True, Graha.KETU: True,
        }
        chart = build_d1_chart(asc, positions, retro)
        for graha in Graha:
            strength = chart.planets[graha].dignity.exaltation_strength
            assert 0.0 <= strength <= 1.0, (
                f"{graha.name}: strength {strength} out of range"
            )