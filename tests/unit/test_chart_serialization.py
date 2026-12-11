"""D1 chart JSON serialization tests.

Verifies the API contract: the serialized chart contains all
expected fields, enums are strings, and the structure matches the
Pydantic schema.
"""

import json

import pytest

from app.domain.charts.d1 import build_d1_chart
from app.domain.charts.serialization import chart_to_response
from app.domain.charts.types import D1Chart
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.sign import longitude_to_sign
from app.schemas.chart import D1ChartResponse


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
def response() -> D1ChartResponse:
    chart = build_d1_chart(_ascendant(), POSITIONS, RETROGRADES)
    return chart_to_response(chart, profile_id="prof_test", config=AstrologyConfig())


class TestResponseStructure:
    def test_schema_version(self, response: D1ChartResponse) -> None:
        assert response.schema_version == "1.0"

    def test_profile_id(self, response: D1ChartResponse) -> None:
        assert response.profile_id == "prof_test"

    def test_ascendant_is_cancer(self, response: D1ChartResponse) -> None:
        assert response.ascendant.sign_index == 3
        assert response.ascendant.sign_name == "Cancer"

    def test_conventions_recorded(self, response: D1ChartResponse) -> None:
        c = response.conventions_used
        assert c.ayanamsa == "LAHIRI"
        assert c.node_type == "mean"
        assert c.house_system == "WHOLE_SIGN"
        assert c.zodiac == "SIDEREAL"

    def test_nine_planets(self, response: D1ChartResponse) -> None:
        assert len(response.planets) == 9
        for name in ["SUN", "MOON", "MARS", "MERCURY", "JUPITER",
                     "VENUS", "SATURN", "RAHU", "KETU"]:
            assert name in response.planets

    def test_twelve_houses(self, response: D1ChartResponse) -> None:
        assert set(response.houses.keys()) == set(range(1, 13))

    def test_twelve_signs(self, response: D1ChartResponse) -> None:
        assert set(response.signs.keys()) == set(range(12))

    def test_one_conjunction(self, response: D1ChartResponse) -> None:
        assert len(response.conjunctions) == 1
        c = response.conjunctions[0]
        assert c.sign_name == "Aries"
        assert c.house_number == 10
        assert set(c.planets) == {"JUPITER", "SATURN"}
        assert c.is_stellium is False

    def test_nineteen_aspects(self, response: D1ChartResponse) -> None:
        assert len(response.aspects) == 19


class TestPlanetDetails:
    def test_mercury_is_combust_and_retrograde(
        self, response: D1ChartResponse
    ) -> None:
        merc = response.planets["MERCURY"]
        assert merc.is_retrograde is True
        assert merc.combustion.is_combust is True
        assert merc.combustion.separation == pytest.approx(1.947, abs=0.01)

    def test_venus_debilitated(self, response: D1ChartResponse) -> None:
        venus = response.planets["VENUS"]
        assert venus.dignity.is_debilitated is True
        assert venus.dignity.primary == "debilitated"

    def test_saturn_debilitated(self, response: D1ChartResponse) -> None:
        sat = response.planets["SATURN"]
        assert sat.dignity.is_debilitated is True
        assert sat.dignity.exaltation_strength < 0.01

    def test_moon_nakshatra_pada(self, response: D1ChartResponse) -> None:
        moon = response.planets["MOON"]
        assert moon.nakshatra_name == "Dhanishta"
        assert moon.pada == 4
        assert moon.house_number == 8


class TestHouseDetails:
    def test_house_1_lord_is_moon(self, response: D1ChartResponse) -> None:
        h1 = response.houses[1]
        assert h1.sign_name == "Cancer"
        assert h1.house_lord == "Moon"
        assert h1.planets == ["RAHU"]

    def test_house_10_lord_is_mars(self, response: D1ChartResponse) -> None:
        h10 = response.houses[10]
        assert h10.sign_name == "Aries"
        assert h10.house_lord == "Mars"
        assert set(h10.planets) == {"JUPITER", "SATURN"}

    def test_house_2_empty(self, response: D1ChartResponse) -> None:
        h2 = response.houses[2]
        assert h2.planets == []


class TestJSONSerializability:
    def test_response_is_json_serializable(self, response: D1ChartResponse) -> None:
        """The response must serialize to JSON without custom encoders."""
        json_str = response.model_dump_json()
        data = json.loads(json_str)
        assert data["schema_version"] == "1.0"
        assert data["ascendant"]["sign_name"] == "Cancer"
        assert "SUN" in data["planets"]

    def test_roundtrip_validation(self, response: D1ChartResponse) -> None:
        """Deserialize back and verify key fields survive."""
        data = json.loads(response.model_dump_json())
        restored = D1ChartResponse.model_validate(data)
        assert restored.profile_id == response.profile_id
        assert restored.planets["MERCURY"].combustion.is_combust is True

    def test_enum_values_are_strings(self, response: D1ChartResponse) -> None:
        data = json.loads(response.model_dump_json())
        assert data["planets"]["MARS"]["graha"] == "MARS"
        assert data["conjunctions"][0]["planets"] == ["JUPITER", "SATURN"]
        assert data["houses"]["1"]["house_lord"] == "Moon"