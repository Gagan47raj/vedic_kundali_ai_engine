"""D1 chart structure tests.

Verifies the assembled chart against the test profile's
Phase 3.8 reference positions and Phase 4.2 house assignments.
"""

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.types import D1Chart, HouseInfo, PlanetInChart
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign


# Phase 3.12 golden snapshot values
ASC_LONGITUDE = 114.837027

POSITIONS = {
    Graha.SUN: PlanetPosition(210.078549, 0.000064, 0.987, 1.007717),
    Graha.MOON: PlanetPosition(304.384765, -1.863761, 0.0025, 12.625949),
    Graha.MARS: PlanetPosition(268.887028, -1.564142, 1.5, 0.757699),
    Graha.MERCURY: PlanetPosition(208.131337, 0.551537, 1.2, -1.32388),
    Graha.JUPITER: PlanetPosition(3.067722, -1.482186, 5.2, -0.10609),
    Graha.VENUS: PlanetPosition(164.403784, 1.56873, 1.2, 1.096683),
    Graha.SATURN: PlanetPosition(19.034319, -2.604633, 9.5, -0.078493),
    Graha.RAHU: PlanetPosition(103.611808, 0.0, 0.0025, -0.052992),
    Graha.KETU: PlanetPosition(283.611808, -0.0, 0.0025, -0.052992),
}

RETROGRADES = {
    Graha.SUN: False, Graha.MOON: False, Graha.MARS: False,
    Graha.MERCURY: True, Graha.JUPITER: True, Graha.VENUS: False,
    Graha.SATURN: True, Graha.RAHU: True, Graha.KETU: True,
}


def _ascendant() -> AscendantResult:
    sign = longitude_to_sign(ASC_LONGITUDE)
    return AscendantResult(
        longitude=ASC_LONGITUDE,
        sign_index=sign.sign_index,
        degree_in_sign=sign.degree_in_sign,
        mc_longitude=21.191046,
    )


@pytest.fixture
def chart() -> D1Chart:
    return build_d1_chart(_ascendant(), POSITIONS, RETROGRADES)


class TestChartAscendant:
    def test_ascendant_is_cancer(self, chart: D1Chart) -> None:
        assert chart.ascendant.sign_index == 3
        assert chart.ascendant.sign_name == "Cancer"
        assert chart.ascendant.longitude == pytest.approx(114.837027)


class TestChartPlanets:
    def test_all_nine_planets_present(self, chart: D1Chart) -> None:
        assert set(chart.planets.keys()) == set(Graha)

    def test_sun_in_house_5(self, chart: D1Chart) -> None:
        sun = chart.planets[Graha.SUN]
        assert sun.house_number == 5
        assert sun.sign_name == "Scorpio"
        assert sun.nakshatra_name == "Vishakha"
        assert sun.pada == 4
        assert sun.is_retrograde is False

    def test_moon_in_house_8(self, chart: D1Chart) -> None:
        moon = chart.planets[Graha.MOON]
        assert moon.house_number == 8
        assert moon.sign_name == "Aquarius"
        assert moon.nakshatra_name == "Dhanishta"
        assert moon.pada == 4

    def test_mercury_retrograde_in_house_4(self, chart: D1Chart) -> None:
        merc = chart.planets[Graha.MERCURY]
        assert merc.house_number == 4
        assert merc.sign_name == "Libra"
        assert merc.is_retrograde is True

    def test_jupiter_in_house_10(self, chart: D1Chart) -> None:
        jup = chart.planets[Graha.JUPITER]
        assert jup.house_number == 10
        assert jup.sign_name == "Aries"
        assert jup.is_retrograde is True

    def test_saturn_in_house_10(self, chart: D1Chart) -> None:
        sat = chart.planets[Graha.SATURN]
        assert sat.house_number == 10
        assert sat.sign_name == "Aries"
        assert sat.is_retrograde is True

    def test_rahu_in_house_1(self, chart: D1Chart) -> None:
        rahu = chart.planets[Graha.RAHU]
        assert rahu.house_number == 1
        assert rahu.sign_name == "Cancer"

    def test_ketu_in_house_7(self, chart: D1Chart) -> None:
        ketu = chart.planets[Graha.KETU]
        assert ketu.house_number == 7
        assert ketu.sign_name == "Capricorn"


class TestChartHouses:
    def test_twelve_houses(self, chart: D1Chart) -> None:
        assert set(chart.houses.keys()) == set(range(1, 13))

    def test_house_1_is_cancer(self, chart: D1Chart) -> None:
        h1 = chart.houses[1]
        assert h1.sign_index == 3
        assert h1.sign_name == "Cancer"
        assert Graha.RAHU in h1.planets

    def test_house_5_has_sun_only(self, chart: D1Chart) -> None:
        h5 = chart.houses[5]
        assert h5.sign_name == "Scorpio"
        assert h5.planets == (Graha.SUN,)

    def test_house_10_has_jupiter_and_saturn(self, chart: D1Chart) -> None:
        h10 = chart.houses[10]
        assert h10.sign_name == "Aries"
        assert set(h10.planets) == {Graha.JUPITER, Graha.SATURN}

    def test_house_2_leo_is_empty(self, chart: D1Chart) -> None:
        h2 = chart.houses[2]
        assert h2.sign_name == "Leo"
        assert h2.planets == ()

    def test_house_4_has_mercury(self, chart: D1Chart) -> None:
        h4 = chart.houses[4]
        assert h4.sign_name == "Libra"
        assert h4.planets == (Graha.MERCURY,)


class TestChartSigns:
    def test_twelve_signs(self, chart: D1Chart) -> None:
        assert set(chart.signs.keys()) == set(range(12))

    def test_aries_has_jupiter_and_saturn(self, chart: D1Chart) -> None:
        aries = chart.signs[0]
        assert aries.sign_name == "Aries"
        assert set(aries.planets) == {Graha.JUPITER, Graha.SATURN}

    def test_cancer_has_rahu(self, chart: D1Chart) -> None:
        cancer = chart.signs[3]
        assert cancer.sign_name == "Cancer"
        assert cancer.planets == (Graha.RAHU,)

    def test_scorpio_has_sun(self, chart: D1Chart) -> None:
        scorpio = chart.signs[7]
        assert scorpio.sign_name == "Scorpio"
        assert scorpio.planets == (Graha.SUN,)


class TestChartInvariants:
    def test_each_planet_appears_in_exactly_one_house(self, chart: D1Chart) -> None:
        for graha in Graha:
            houses_with_graha = [
                h for h, info in chart.houses.items()
                if graha in info.planets
            ]
            assert len(houses_with_graha) == 1

    def test_each_planet_appears_in_exactly_one_sign(self, chart: D1Chart) -> None:
        for graha in Graha:
            signs_with_graha = [
                s for s, info in chart.signs.items()
                if graha in info.planets
            ]
            assert len(signs_with_graha) == 1

    def test_house_and_sign_agree_on_planet_placement(self, chart: D1Chart) -> None:
        """The planet's house and sign views must be consistent."""
        for graha, planet in chart.planets.items():
            assert graha in chart.houses[planet.house_number].planets
            assert graha in chart.signs[planet.sign_index].planets

    def test_all_nine_planets_accounted_for(self, chart: D1Chart) -> None:
        total_in_houses = sum(len(h.planets) for h in chart.houses.values())
        assert total_in_houses == 9

    def test_house_sign_table_matches_chart(self, chart: D1Chart) -> None:
        """Each house's sign must match the Whole Sign progression."""
        asc = chart.ascendant.sign_index
        for h, info in chart.houses.items():
            expected_sign = (asc + h - 1) % 12
            assert info.sign_index == expected_sign

    def test_planet_in_chart_matches_house_view(self, chart: D1Chart) -> None:
        for graha, planet in chart.planets.items():
            h = chart.houses[planet.house_number]
            assert planet.sign_index == h.sign_index
            assert planet.sign_name == h.sign_name