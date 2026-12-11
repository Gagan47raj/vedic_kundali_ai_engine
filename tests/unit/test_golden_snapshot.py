"""Regression tripwire: engine output must match the golden snapshot.

If this test fails, something changed in the calculation engine:
- pysweph version bump
- .se1 data file change
- Ayanamsa mode change
- Node type default change
- Nakshatra table edit
- Julian Day conversion change

To resolve:
1. Inspect the failure. It will show which field diverged.
2. If the change is intentional, regenerate:
       python -m scripts.regenerate_golden
   and review `git diff tests/fixtures/test_profile_golden.json`.
3. Commit both the code change and the regenerated snapshot together.

Do not regenerate the snapshot to make a failure "go away" without
understanding why it failed.
"""

import json
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.domain.conventions.config import AstrologyConfig
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    get_lahiri_ayanamsa,
    julian_day,
    sidereal_ascendant,
    sidereal_graha_positions,
)
from app.domain.ephemeris.ayanamsa import lahiri_ayanamsa
from app.domain.ephemeris.retrograde import classify_all_retrograde
from app.domain.ephemeris.types import Graha
from app.domain.veda.nakshatra import longitude_to_nakshatra


GOLDEN_PATH = Path(__file__).resolve().parent.parent / "fixtures" / "test_profile_golden.json"


@pytest.fixture(scope="module")
def golden() -> dict:
    if not GOLDEN_PATH.exists():
        pytest.skip(
            f"Golden snapshot not found at {GOLDEN_PATH}. "
            "Run: python -m scripts.regenerate_golden"
        )
    return json.loads(GOLDEN_PATH.read_text())


@pytest.fixture(scope="module", autouse=True)
def ephemeris() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


class TestGoldenSnapshot:
    def test_julian_day(self, golden: dict) -> None:
        assert julian_day(1999, 11, 16, 18.0) == pytest.approx(
            golden["julian_day"], abs=1e-6
        )

    def test_ayanamsa(self, golden: dict) -> None:
        jd = julian_day(1999, 11, 16, 18.0)
        assert get_lahiri_ayanamsa(jd) == pytest.approx(
            golden["ayanamsa_degrees"], abs=1e-6
        )

    def test_ascendant(self, golden: dict) -> None:
        jd = julian_day(1999, 11, 16, 18.0)
        asc = sidereal_ascendant(jd, 28.62137, 77.2148)
        assert asc.longitude == pytest.approx(
            golden["ascendant"]["longitude"], abs=1e-6
        )
        assert asc.sign_index == golden["ascendant"]["sign_index"]
        assert asc.degree_in_sign == pytest.approx(
            golden["ascendant"]["degree_in_sign"], abs=1e-6
        )

    def test_grahas_positions(self, golden: dict) -> None:
        jd = julian_day(1999, 11, 16, 18.0)
        positions = sidereal_graha_positions(jd, AstrologyConfig())
        for graha in Graha:
            expected = golden["grahas"][graha.name]
            actual = positions[graha]
            assert actual.longitude == pytest.approx(
                expected["longitude"], abs=1e-6
            ), f"{graha.name} longitude drifted"
            assert actual.speed_longitude == pytest.approx(
                expected["speed_longitude"], abs=1e-6
            ), f"{graha.name} speed drifted"

    def test_grahas_retrograde_status(self, golden: dict) -> None:
        jd = julian_day(1999, 11, 16, 18.0)
        positions = sidereal_graha_positions(jd, AstrologyConfig())
        retro = classify_all_retrograde(positions)
        for graha in Graha:
            expected = golden["grahas"][graha.name]["is_retrograde"]
            assert retro[graha].is_retrograde is expected, (
                f"{graha.name} retrograde status drifted"
            )

    def test_grahas_nakshatra(self, golden: dict) -> None:
        jd = julian_day(1999, 11, 16, 18.0)
        positions = sidereal_graha_positions(jd, AstrologyConfig())
        for graha in Graha:
            expected = golden["grahas"][graha.name]
            nak = longitude_to_nakshatra(positions[graha].longitude)
            assert nak.nakshatra_name == expected["nakshatra"], (
                f"{graha.name} nakshatra drifted"
            )
            assert nak.pada == expected["pada"], (
                f"{graha.name} pada drifted"
            )
            assert nak.lord == expected["nakshatra_lord"]