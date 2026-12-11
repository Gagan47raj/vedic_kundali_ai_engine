"""Vedic aspect tests.

Pinned to the test profile's chart structure:

House 1: Cancer (Rahu)
House 2: Leo (empty)
House 3: Virgo (Venus)
House 4: Libra (Mercury)
House 5: Scorpio (Sun)
House 6: Sagittarius (Mars)
House 7: Capricorn (Ketu)
House 8: Aquarius (Moon)
House 9: Pisces (empty)
House 10: Aries (Jupiter, Saturn)
House 11: Taurus (empty)
House 12: Gemini (empty)

Expected aspects:
- Sun (H5): 7th -> H11 (Taurus, empty)
- Moon (H8): 7th -> H2 (Leo, empty)
- Mars (H6): 4th -> H9 (Pisces, empty); 7th -> H12 (Gemini, empty); 8th -> H1 (Cancer, Rahu)
- Mercury (H4): 7th -> H10 (Aries, Jupiter, Saturn)
- Jupiter (H10): 5th -> H2 (Leo, empty); 7th -> H4 (Libra, Mercury); 9th -> H6 (Sagittarius, Mars)
- Venus (H3): 7th -> H9 (Pisces, empty)
- Saturn (H10): 3rd -> H12 (Gemini, empty); 7th -> H4 (Libra, Mercury); 10th -> H7 (Capricorn, Ketu)
- Rahu (H1): 5th -> H5 (Scorpio, Sun); 7th -> H7 (Capricorn, Ketu); 9th -> H9 (Pisces, empty)
- Ketu (H7): 5th -> H11 (Taurus, empty); 7th -> H1 (Cancer, Rahu); 9th -> H3 (Virgo, Venus)

Total aspects: 1+1+3+1+3+1+3+3+3 = 19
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


def _aspects_from(chart: D1Chart, planet: Graha) -> list:
    return [a for a in chart.aspects if a.aspecting_planet == planet]


class TestAspectCounts:
    def test_total_aspects(self, chart: D1Chart) -> None:
        # 4 planets (Sun, Moon, Mercury, Venus) x 1 + Mars x 3
        # + Jupiter x 3 + Saturn x 3 + Rahu x 3 + Ketu x 3 = 19
        assert len(chart.aspects) == 19

    def test_each_planet_aspect_count(self, chart: D1Chart) -> None:
        expected = {
            Graha.SUN: 1, Graha.MOON: 1, Graha.MERCURY: 1, Graha.VENUS: 1,
            Graha.MARS: 3, Graha.JUPITER: 3, Graha.SATURN: 3,
            Graha.RAHU: 3, Graha.KETU: 3,
        }
        for planet, count in expected.items():
            assert len(_aspects_from(chart, planet)) == count, (
                f"{planet.name}: expected {count} aspects"
            )


class TestJupiterAspects:
    def test_jupiter_has_three_aspects(self, chart: D1Chart) -> None:
        aspects = _aspects_from(chart, Graha.JUPITER)
        assert len(aspects) == 3
        types = [a.aspect_type for a in aspects]
        assert types == ["5th", "7th", "9th"]

    def test_jupiter_aspects_house_2(self, chart: D1Chart) -> None:
        jup = _aspects_from(chart, Graha.JUPITER)
        fifth = next(a for a in jup if a.aspect_type == "5th")
        assert fifth.aspected_house == 2
        assert fifth.aspected_sign_name == "Leo"
        assert fifth.aspected_planets == ()

    def test_jupiter_aspects_mercury_in_house_4(self, chart: D1Chart) -> None:
        jup = _aspects_from(chart, Graha.JUPITER)
        seventh = next(a for a in jup if a.aspect_type == "7th")
        assert seventh.aspected_house == 4
        assert seventh.aspected_sign_name == "Libra"
        assert seventh.aspected_planets == (Graha.MERCURY,)

    def test_jupiter_aspects_mars_in_house_6(self, chart: D1Chart) -> None:
        jup = _aspects_from(chart, Graha.JUPITER)
        ninth = next(a for a in jup if a.aspect_type == "9th")
        assert ninth.aspected_house == 6
        assert ninth.aspected_planets == (Graha.MARS,)


class TestSaturnAspects:
    def test_saturn_aspect_types(self, chart: D1Chart) -> None:
        aspects = _aspects_from(chart, Graha.SATURN)
        types = [a.aspect_type for a in aspects]
        assert types == ["3rd", "7th", "10th"]

    def test_saturn_aspects_mercury_in_house_4(self, chart: D1Chart) -> None:
        sat = _aspects_from(chart, Graha.SATURN)
        seventh = next(a for a in sat if a.aspect_type == "7th")
        assert seventh.aspected_house == 4
        assert seventh.aspected_planets == (Graha.MERCURY,)

    def test_saturn_aspects_ketu_in_house_7(self, chart: D1Chart) -> None:
        sat = _aspects_from(chart, Graha.SATURN)
        tenth = next(a for a in sat if a.aspect_type == "10th")
        assert tenth.aspected_house == 7
        assert tenth.aspected_planets == (Graha.KETU,)


class TestMarsAspects:
    def test_mars_aspect_types(self, chart: D1Chart) -> None:
        aspects = _aspects_from(chart, Graha.MARS)
        types = [a.aspect_type for a in aspects]
        assert types == ["4th", "7th", "8th"]

    def test_mars_aspects_rahu_in_house_1(self, chart: D1Chart) -> None:
        mars = _aspects_from(chart, Graha.MARS)
        eighth = next(a for a in mars if a.aspect_type == "8th")
        assert eighth.aspected_house == 1
        assert eighth.aspected_planets == (Graha.RAHU,)


class TestSevenOnlyPlanets:
    @pytest.mark.parametrize("planet", [Graha.SUN, Graha.MOON, Graha.MERCURY, Graha.VENUS])
    def test_only_seventh_aspect(self, chart: D1Chart, planet: Graha) -> None:
        aspects = _aspects_from(chart, planet)
        assert len(aspects) == 1
        assert aspects[0].aspect_type == "7th"


class TestNodeAspects:
    def test_rahu_aspects_sun_in_house_5(self, chart: D1Chart) -> None:
        rahu = _aspects_from(chart, Graha.RAHU)
        fifth = next(a for a in rahu if a.aspect_type == "5th")
        assert fifth.aspected_house == 5
        assert fifth.aspected_planets == (Graha.SUN,)

    def test_rahu_aspects_ketu_in_house_7(self, chart: D1Chart) -> None:
        rahu = _aspects_from(chart, Graha.RAHU)
        seventh = next(a for a in rahu if a.aspect_type == "7th")
        assert seventh.aspected_house == 7
        assert seventh.aspected_planets == (Graha.KETU,)

    def test_ketu_aspects_rahu_in_house_1(self, chart: D1Chart) -> None:
        ketu = _aspects_from(chart, Graha.KETU)
        seventh = next(a for a in ketu if a.aspect_type == "7th")
        assert seventh.aspected_house == 1
        assert seventh.aspected_planets == (Graha.RAHU,)

    def test_ketu_aspects_venus_in_house_3(self, chart: D1Chart) -> None:
        ketu = _aspects_from(chart, Graha.KETU)
        ninth = next(a for a in ketu if a.aspect_type == "9th")
        assert ninth.aspected_house == 3
        assert ninth.aspected_planets == (Graha.VENUS,)


class TestAllAspectedHousesValid:
    def test_all_aspected_houses_in_range(self, chart: D1Chart) -> None:
        for aspect in chart.aspects:
            assert 1 <= aspect.aspected_house <= 12

    def test_no_self_aspects(self, chart: D1Chart) -> None:
        """A planet never aspects its own house with these rules."""
        for aspect in chart.aspects:
            planet_house = chart.planets[aspect.aspecting_planet].house_number
            assert aspect.aspected_house != planet_house

    def test_aspected_planets_match_house_contents(self, chart: D1Chart) -> None:
        """The aspected_planets tuple must equal the house's planets."""
        for aspect in chart.aspects:
            house_info = chart.houses[aspect.aspected_house]
            assert aspect.aspected_planets == house_info.planets
            assert aspect.aspected_sign_index == house_info.sign_index