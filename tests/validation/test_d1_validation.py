"""Full D1 chart validation against independent reference.

This test validates the complete D1 chart for the canonical test profile
against a reference table derived from:
- Swiss Ephemeris 2.10.04 output (graha longitudes)
- Phase 3.12 golden snapshot (Ascendant)
- Classical Parashari rules (houses, lords, conjunctions, aspects,
  dignity, combustion)

If this test fails, either:
1. The calculation engine changed (regression), OR
2. The reference table is wrong (investigate before changing either).

Do not update the reference table to make a failure "go away" without
understanding why it failed.
"""

from datetime import UTC, date, datetime, time

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.serialization import chart_to_response
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign
from app.schemas.chart import D1ChartResponse


# ---------------------------------------------------------------------------
# Reference data — from Swiss Ephemeris 2.10.04 (Phase 3.8)
# ---------------------------------------------------------------------------

REFERENCE_ASC_LONGITUDE = 114.837027  # Cancer 24.837027°

REFERENCE_GRAHAS = {
    # graha: (sign_index, sign_name, degree_in_sign, house_number)
    "SUN":     (7,  "Scorpio",     0.078549, 5),
    "MOON":    (10, "Aquarius",    4.384765, 8),
    "MARS":    (8,  "Sagittarius", 28.887028, 6),
    "MERCURY": (6,  "Libra",       28.131337, 4),
    "JUPITER": (0,  "Aries",       3.067722, 10),
    "VENUS":   (5,  "Virgo",       14.403784, 3),
    "SATURN":  (0,  "Aries",       19.034319, 10),
    "RAHU":    (3,  "Cancer",      13.611808, 1),
    "KETU":    (9,  "Capricorn",   13.611808, 7),
}

REFERENCE_HOUSE_LORDS = {
    1: "Moon", 2: "Sun", 3: "Mercury", 4: "Venus",
    5: "Mars", 6: "Jupiter", 7: "Saturn", 8: "Saturn",
    9: "Jupiter", 10: "Mars", 11: "Venus", 12: "Mercury",
}

REFERENCE_HOUSE_SIGNS = {
    1: (3, "Cancer"), 2: (4, "Leo"), 3: (5, "Virgo"),
    4: (6, "Libra"), 5: (7, "Scorpio"), 6: (8, "Sagittarius"),
    7: (9, "Capricorn"), 8: (10, "Aquarius"), 9: (11, "Pisces"),
    10: (0, "Aries"), 11: (1, "Taurus"), 12: (2, "Gemini"),
}

REFERENCE_CONJUNCTIONS = [
    # (sign_index, sign_name, house_number, planets, is_stellium)
    (0, "Aries", 10, {"JUPITER", "SATURN"}, False),
]

REFERENCE_DEBILITATED = {"VENUS", "SATURN"}
REFERENCE_COMBUST = {"MERCURY"}
REFERENCE_RETROGRADE = {"MERCURY", "JUPITER", "SATURN", "RAHU", "KETU"}


# ---------------------------------------------------------------------------
# Build the chart under test
# ---------------------------------------------------------------------------


def _build_chart() -> D1ChartResponse:
    positions = {
        Graha.SUN:     PlanetPosition(210.078549, 0.000064, 1.0,  1.007717),
        Graha.MOON:    PlanetPosition(304.384765, -1.863761, 1.0, 12.625949),
        Graha.MARS:    PlanetPosition(268.887028, -1.564142, 1.0, 0.757699),
        Graha.MERCURY: PlanetPosition(208.131337, 0.551537, 1.0, -1.32388),
        Graha.JUPITER: PlanetPosition(3.067722, -1.482186, 1.0, -0.10609),
        Graha.VENUS:   PlanetPosition(164.403784, 1.56873, 1.0, 1.096683),
        Graha.SATURN:  PlanetPosition(19.034319, -2.604633, 1.0, -0.078493),
        Graha.RAHU:    PlanetPosition(103.611808, 0.0, 1.0, -0.052992),
        Graha.KETU:    PlanetPosition(283.611808, -0.0, 1.0, -0.052992),
    }
    retrogrades = {
        Graha.SUN: False, Graha.MOON: False, Graha.MARS: False,
        Graha.MERCURY: True, Graha.JUPITER: True, Graha.VENUS: False,
        Graha.SATURN: True, Graha.RAHU: True, Graha.KETU: True,
    }

    sign = longitude_to_sign(REFERENCE_ASC_LONGITUDE)
    asc = AscendantResult(
        longitude=REFERENCE_ASC_LONGITUDE,
        sign_index=sign.sign_index,
        degree_in_sign=sign.degree_in_sign,
        mc_longitude=21.191046,
    )
    chart = build_d1_chart(asc, positions, retrogrades)
    return chart_to_response(chart, profile_id="prof_validation", config=AstrologyConfig())


@pytest.fixture(scope="module")
def response() -> D1ChartResponse:
    return _build_chart()


# ---------------------------------------------------------------------------
# Ascendant
# ---------------------------------------------------------------------------


class TestAscendant:
    def test_longitude(self, response: D1ChartResponse) -> None:
        assert response.ascendant.longitude == pytest.approx(REFERENCE_ASC_LONGITUDE, abs=1e-6)

    def test_sign_is_cancer(self, response: D1ChartResponse) -> None:
        assert response.ascendant.sign_index == 3
        assert response.ascendant.sign_name == "Cancer"

    def test_degree_in_cancer(self, response: D1ChartResponse) -> None:
        assert response.ascendant.degree_in_sign == pytest.approx(24.837027, abs=1e-6)


# ---------------------------------------------------------------------------
# Graha placements
# ---------------------------------------------------------------------------


class TestGrahaPlacements:
    @pytest.mark.parametrize("graha_name", list(REFERENCE_GRAHAS.keys()))
    def test_sign_and_house(self, response: D1ChartResponse, graha_name: str) -> None:
        ref_sign, ref_sign_name, ref_degree, ref_house = REFERENCE_GRAHAS[graha_name]
        planet = response.planets[graha_name]
        assert planet.sign_index == ref_sign, f"{graha_name} sign index"
        assert planet.sign_name == ref_sign_name, f"{graha_name} sign name"
        assert planet.degree_in_sign == pytest.approx(ref_degree, abs=1e-3), (
            f"{graha_name} degree"
        )
        assert planet.house_number == ref_house, f"{graha_name} house"

    def test_all_nine_present(self, response: D1ChartResponse) -> None:
        assert set(response.planets.keys()) == set(REFERENCE_GRAHAS.keys())


# ---------------------------------------------------------------------------
# Houses
# ---------------------------------------------------------------------------


class TestHouses:
    @pytest.mark.parametrize("house_number", list(REFERENCE_HOUSE_SIGNS.keys()))
    def test_house_sign(self, response: D1ChartResponse, house_number: int) -> None:
        ref_sign, ref_sign_name = REFERENCE_HOUSE_SIGNS[house_number]
        h = response.houses[house_number]
        assert h.sign_index == ref_sign
        assert h.sign_name == ref_sign_name

    @pytest.mark.parametrize("house_number", list(REFERENCE_HOUSE_LORDS.keys()))
    def test_house_lord(self, response: D1ChartResponse, house_number: int) -> None:
        h = response.houses[house_number]
        assert h.house_lord == REFERENCE_HOUSE_LORDS[house_number]

    def test_twelve_houses(self, response: D1ChartResponse) -> None:
        assert len(response.houses) == 12

    def test_house_1_cancer_moon(self, response: D1ChartResponse) -> None:
        h = response.houses[1]
        assert h.sign_name == "Cancer"
        assert h.house_lord == "Moon"
        assert "RAHU" in h.planets

    def test_house_10_aries_mars(self, response: D1ChartResponse) -> None:
        h = response.houses[10]
        assert h.sign_name == "Aries"
        assert h.house_lord == "Mars"
        assert set(h.planets) == {"JUPITER", "SATURN"}

    def test_house_2_leo_empty(self, response: D1ChartResponse) -> None:
        h = response.houses[2]
        assert h.sign_name == "Leo"
        assert h.planets == []


# ---------------------------------------------------------------------------
# Signs
# ---------------------------------------------------------------------------


class TestSigns:
    def test_twelve_signs(self, response: D1ChartResponse) -> None:
        assert len(response.signs) == 12

    def test_aries_has_jupiter_saturn(self, response: D1ChartResponse) -> None:
        aries = response.signs[0]
        assert aries.sign_name == "Aries"
        assert set(aries.planets) == {"JUPITER", "SATURN"}

    def test_cancer_has_rahu(self, response: D1ChartResponse) -> None:
        cancer = response.signs[3]
        assert cancer.sign_name == "Cancer"
        assert cancer.planets == ["RAHU"]

    def test_scorpio_has_sun(self, response: D1ChartResponse) -> None:
        scorpio = response.signs[7]
        assert scorpio.sign_name == "Scorpio"
        assert scorpio.planets == ["SUN"]

    def test_aquarius_has_moon(self, response: D1ChartResponse) -> None:
        aquarius = response.signs[10]
        assert aquarius.sign_name == "Aquarius"
        assert aquarius.planets == ["MOON"]


# ---------------------------------------------------------------------------
# Conjunctions
# ---------------------------------------------------------------------------


class TestConjunctions:
    def test_exactly_one_conjunction(self, response: D1ChartResponse) -> None:
        assert len(response.conjunctions) == 1

    def test_jupiter_saturn_in_aries(self, response: D1ChartResponse) -> None:
        c = response.conjunctions[0]
        assert c.sign_index == 0
        assert c.sign_name == "Aries"
        assert c.house_number == 10
        assert set(c.planets) == {"JUPITER", "SATURN"}
        assert c.is_stellium is False


# ---------------------------------------------------------------------------
# Aspects
# ---------------------------------------------------------------------------


class TestAspects:
    def test_nineteen_aspects(self, response: D1ChartResponse) -> None:
        assert len(response.aspects) == 19

    def test_jupiter_aspects_mercury(self, response: D1ChartResponse) -> None:
        """Jupiter (H10) 7th aspect → H4 (Libra, Mercury)."""
        jup = [a for a in response.aspects if a.aspecting_planet == "JUPITER"]
        seventh = next(a for a in jup if a.aspect_type == "7th")
        assert seventh.aspected_house == 4
        assert seventh.aspected_planets == ["MERCURY"]

    def test_saturn_aspects_ketu(self, response: D1ChartResponse) -> None:
        """Saturn (H10) 10th aspect → H7 (Capricorn, Ketu)."""
        sat = [a for a in response.aspects if a.aspecting_planet == "SATURN"]
        tenth = next(a for a in sat if a.aspect_type == "10th")
        assert tenth.aspected_house == 7
        assert tenth.aspected_planets == ["KETU"]

    def test_mars_aspects_rahu(self, response: D1ChartResponse) -> None:
        """Mars (H6) 8th aspect → H1 (Cancer, Rahu)."""
        mars = [a for a in response.aspects if a.aspecting_planet == "MARS"]
        eighth = next(a for a in mars if a.aspect_type == "8th")
        assert eighth.aspected_house == 1
        assert eighth.aspected_planets == ["RAHU"]

    def test_no_self_aspects(self, response: D1ChartResponse) -> None:
        for aspect in response.aspects:
            planet_house = response.planets[aspect.aspecting_planet].house_number
            assert aspect.aspected_house != planet_house


# ---------------------------------------------------------------------------
# Dignity
# ---------------------------------------------------------------------------


class TestDignity:
    def test_venus_debilitated(self, response: D1ChartResponse) -> None:
        venus = response.planets["VENUS"]
        assert venus.dignity.is_debilitated is True
        assert venus.dignity.primary == "debilitated"
        assert venus.dignity.exaltation_strength == pytest.approx(0.06998, abs=0.001)

    def test_saturn_debilitated(self, response: D1ChartResponse) -> None:
        sat = response.planets["SATURN"]
        assert sat.dignity.is_debilitated is True
        assert sat.dignity.exaltation_strength == pytest.approx(0.005, abs=0.01)

    def test_all_others_neutral(self, response: D1ChartResponse) -> None:
        neutral_expected = {"SUN", "MOON", "MARS", "MERCURY", "JUPITER", "RAHU", "KETU"}
        for name in neutral_expected:
            assert response.planets[name].dignity.primary == "neutral", (
                f"{name} should be neutral, got {response.planets[name].dignity.primary}"
            )

    def test_saturn_weaker_than_venus(self, response: D1ChartResponse) -> None:
        sat_strength = response.planets["SATURN"].dignity.exaltation_strength
        venus_strength = response.planets["VENUS"].dignity.exaltation_strength
        assert sat_strength < venus_strength


# ---------------------------------------------------------------------------
# Combustion
# ---------------------------------------------------------------------------


class TestCombustion:
    def test_mercury_combust(self, response: D1ChartResponse) -> None:
        merc = response.planets["MERCURY"]
        assert merc.combustion.is_combust is True
        assert merc.combustion.separation == pytest.approx(1.947, abs=0.01)
        assert merc.combustion.orb == 12.0  # retrograde

    def test_all_others_not_combust(self, response: D1ChartResponse) -> None:
        for name in ["SUN", "MOON", "MARS", "JUPITER", "VENUS", "SATURN", "RAHU", "KETU"]:
            assert response.planets[name].combustion.is_combust is False, (
                f"{name} should not be combust"
            )


# ---------------------------------------------------------------------------
# Retrograde
# ---------------------------------------------------------------------------


class TestRetrograde:
    def test_retrograde_set(self, response: D1ChartResponse) -> None:
        retro = {
            name for name, planet in response.planets.items()
            if planet.is_retrograde
        }
        assert retro == REFERENCE_RETROGRADE

    def test_sun_moon_never_retrograde(self, response: D1ChartResponse) -> None:
        assert response.planets["SUN"].is_retrograde is False
        assert response.planets["MOON"].is_retrograde is False


# ---------------------------------------------------------------------------
# Nakshatra and Pada
# ---------------------------------------------------------------------------


class TestNakshatra:
    def test_moon_dhanishta_pada_4(self, response: D1ChartResponse) -> None:
        moon = response.planets["MOON"]
        assert moon.nakshatra_name == "Dhanishta"
        assert moon.pada == 4

    def test_mercury_vishakha_pada_3(self, response: D1ChartResponse) -> None:
        merc = response.planets["MERCURY"]
        assert merc.nakshatra_name == "Vishakha"
        assert merc.pada == 3


# ---------------------------------------------------------------------------
# Conventions and schema
# ---------------------------------------------------------------------------


class TestConventions:
    def test_schema_version(self, response: D1ChartResponse) -> None:
        assert response.schema_version == "1.0"

    def test_conventions_recorded(self, response: D1ChartResponse) -> None:
        c = response.conventions_used
        assert c.ayanamsa == "LAHIRI"
        assert c.node_type == "mean"
        assert c.house_system == "WHOLE_SIGN"
        assert c.zodiac == "SIDEREAL"