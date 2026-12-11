"""Tests for Manglik compatibility."""

from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.domain.ephemeris.adapter import (
    configure_ephemeris_path,
    sidereal_ascendant,
    sidereal_graha_positions,
    utc_datetime_to_jd,
)
from app.domain.ephemeris.types import AscendantResult, Graha, PlanetPosition
from app.domain.veda.compatibility.manglik import (
    ManglikPairResult,
    compute_manglik_pair,
)
from app.domain.veda.compatibility.types import CompatibilityProfile


@pytest.fixture(scope="module", autouse=True)
def _ephemeris_path() -> None:
    configure_ephemeris_path(get_settings().ephemeris_path)


BIRTH = datetime(1999, 11, 16, 18, 0, 0, tzinfo=UTC)


def _make_profile(
    name: str,
    moon_nak_index: int,
    moon_sign_index: int,
    moon_nak_lord: str,
    moon_sign_lord: str,
) -> CompatibilityProfile:
    return CompatibilityProfile(
        name=name,
        moon_longitude=moon_nak_index * (360.0 / 27.0),
        moon_nakshatra_index=moon_nak_index,
        moon_nakshatra_name=f"NAK{moon_nak_index}",
        moon_nakshatra_pada=1,
        moon_nakshatra_lord=moon_nak_lord,
        moon_sign_index=moon_sign_index,
        moon_sign_name=f"SIGN{moon_sign_index}",
        moon_sign_lord=moon_sign_lord,
    )


@pytest.fixture(scope="module")
def natal() -> tuple[dict[Graha, PlanetPosition], AscendantResult]:
    jd = utc_datetime_to_jd(BIRTH)
    positions = sidereal_graha_positions(jd)
    asc = sidereal_ascendant(jd, 28.62137, 77.2148)
    return positions, asc


class TestManglikPair:
    def test_both_non_manglik(self, natal) -> None:
        """Two non-Manglik profiles -> Excellent."""
        positions, asc = natal
        profile = _make_profile("Test", 22, 3, "Mars", "Moon")
        result = compute_manglik_pair(
            bride=profile,
            groom=profile,
            bride_positions=positions,
            groom_positions=positions,
            bride_ascendant=asc,
            groom_ascendant=asc,
        )
        # Test profile's Mars in Sagittarius (H6) -> not Manglik
        assert result.bride_status.is_manglik is False
        assert result.groom_status.is_manglik is False
        assert result.compatibility == "Excellent"

    def test_manglik_recommendation_present(self, natal) -> None:
        positions, asc = natal
        profile = _make_profile("Test", 22, 3, "Mars", "Moon")
        result = compute_manglik_pair(
            bride=profile,
            groom=profile,
            bride_positions=positions,
            groom_positions=positions,
            bride_ascendant=asc,
            groom_ascendant=asc,
        )
        assert result.recommendation != ""

    def test_compatibility_valid(self, natal) -> None:
        positions, asc = natal
        profile = _make_profile("Test", 22, 3, "Mars", "Moon")
        result = compute_manglik_pair(
            bride=profile,
            groom=profile,
            bride_positions=positions,
            groom_positions=positions,
            bride_ascendant=asc,
            groom_ascendant=asc,
        )
        assert result.compatibility in ("Excellent", "Good", "Challenging")