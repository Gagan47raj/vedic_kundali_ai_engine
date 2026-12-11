"""Tests for Planetary Avastha."""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.domain.veda.avastha.avastha import compute_all_avastha
from app.domain.veda.avastha.baladi_avastha import (
    EVEN_SEQUENCE,
    ODD_SEQUENCE,
    BaladiAvasthaResult,
    compute_baladi_avastha,
)
from app.domain.veda.avastha.deepthadi_avastha import (
    DeepthadiAvasthaResult,
    compute_deepthadi_avastha,
)


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def natal_positions() -> dict[Graha, PlanetPosition]:
    jd = utc_datetime_to_jd(BIRTH)
    return sidereal_graha_positions(jd)


class TestBaladiAvastha:
    def test_sequences_correct(self) -> None:
        assert len(ODD_SEQUENCE) == 5
        assert len(EVEN_SEQUENCE) == 5
        assert ODD_SEQUENCE[0] == "Bala"
        assert EVEN_SEQUENCE[0] == "Mrita"

    def test_odd_sign_segments(self) -> None:
        # Aries 2° -> Bala
        from app.domain.ephemeris.types import PlanetPosition
        pos = PlanetPosition(2.0, 0.0, 1.0, 1.0)
        result = compute_baladi_avastha(Graha.SUN, pos)
        assert result.avastha == "Bala"
        assert result.is_odd_sign is True

    def test_odd_sign_yuva(self) -> None:
        # Aries 15° -> Yuva
        from app.domain.ephemeris.types import PlanetPosition
        pos = PlanetPosition(15.0, 0.0, 1.0, 1.0)
        result = compute_baladi_avastha(Graha.SUN, pos)
        assert result.avastha == "Yuva"

    def test_odd_sign_mrita(self) -> None:
        # Aries 27° -> Mrita
        from app.domain.ephemeris.types import PlanetPosition
        pos = PlanetPosition(27.0, 0.0, 1.0, 1.0)
        result = compute_baladi_avastha(Graha.SUN, pos)
        assert result.avastha == "Mrita"

    def test_even_sign_mrita(self) -> None:
        # Taurus 2° -> Mrita
        from app.domain.ephemeris.types import PlanetPosition
        pos = PlanetPosition(32.0, 0.0, 1.0, 1.0)
        result = compute_baladi_avastha(Graha.SUN, pos)
        assert result.avastha == "Mrita"
        assert result.is_odd_sign is False

    def test_even_sign_yuva(self) -> None:
        # Taurus 15° -> Yuva
        from app.domain.ephemeris.types import PlanetPosition
        pos = PlanetPosition(45.0, 0.0, 1.0, 1.0)
        result = compute_baladi_avastha(Graha.SUN, pos)
        assert result.avastha == "Yuva"

    def test_even_sign_bala(self) -> None:
        # Taurus 27° -> Bala
        from app.domain.ephemeris.types import PlanetPosition
        pos = PlanetPosition(57.0, 0.0, 1.0, 1.0)
        result = compute_baladi_avastha(Graha.SUN, pos)
        assert result.avastha == "Bala"


class TestDeepthadiAvastha:
    def test_exalted_is_deepta(self) -> None:
        from app.domain.ephemeris.types import PlanetPosition
        # Sun at 10° Aries (exalted)
        pos = PlanetPosition(10.0, 0.0, 1.0, 1.0)
        result = compute_deepthadi_avastha(Graha.SUN, pos)
        assert result.avastha == "Deepta"

    def test_debilitated_is_khala(self) -> None:
        from app.domain.ephemeris.types import PlanetPosition
        # Sun at 10° Libra (debilitated)
        pos = PlanetPosition(190.0, 0.0, 1.0, 1.0)
        result = compute_deepthadi_avastha(Graha.SUN, pos)
        assert result.avastha == "Khala"


class TestAllAvastha:
    def test_all_seven_planets(self, natal_positions) -> None:
        results = compute_all_avastha(natal_positions)
        assert len(results) == 7

    def test_all_have_baladi(self, natal_positions) -> None:
        results = compute_all_avastha(natal_positions)
        for planet, result in results.items():
            assert result.baladi.avastha in ODD_SEQUENCE + EVEN_SEQUENCE

    def test_all_have_deepthadi(self, natal_positions) -> None:
        results = compute_all_avastha(natal_positions)
        for planet, result in results.items():
            assert result.deepthadi.avastha in (
                "Deepta", "Swastha", "Mudita", "Shanta", "Peedita", "Khala"
            )

    def test_test_profile_sun(self, natal_positions) -> None:
        results = compute_all_avastha(natal_positions)
        sun = results[Graha.SUN]
        assert sun.baladi.avastha in ODD_SEQUENCE + EVEN_SEQUENCE
        assert sun.deepthadi.avastha in (
            "Deepta", "Swastha", "Mudita", "Shanta", "Peedita", "Khala"
        )