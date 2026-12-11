"""Tests for full compatibility report."""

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
from app.domain.veda.compatibility.report import (
    CompatibilityReport,
    compute_full_report,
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


class TestFullReport:
    def test_report_has_all_components(self, natal) -> None:
        positions, asc = natal
        bride = _make_profile("Bride", 22, 3, "Mars", "Moon")
        groom = _make_profile("Groom", 22, 3, "Mars", "Moon")
        report = compute_full_report(
            bride=bride,
            groom=groom,
            bride_positions=positions,
            groom_positions=positions,
            bride_ascendant=asc,
            groom_ascendant=asc,
        )
        assert report.bride_name == "Bride"
        assert report.groom_name == "Groom"
        assert report.ashtakoota is not None
        assert report.manglik is not None
        assert report.overall_verdict != ""
        assert report.recommendation != ""

    def test_self_match_verdict(self, natal) -> None:
        """Self-match with Ashtakoota 25 and Excellent Manglik -> Highly Recommended."""
        positions, asc = natal
        profile = _make_profile("Test", 22, 3, "Mars", "Moon")
        report = compute_full_report(
            bride=profile,
            groom=profile,
            bride_positions=positions,
            groom_positions=positions,
            bride_ascendant=asc,
            groom_ascendant=asc,
        )
        # Ashtakoota 25, Manglik Excellent -> Highly Recommended
        assert report.overall_verdict == "Highly Recommended"

    def test_verdict_valid(self, natal) -> None:
        positions, asc = natal
        profile = _make_profile("Test", 22, 3, "Mars", "Moon")
        report = compute_full_report(
            bride=profile,
            groom=profile,
            bride_positions=positions,
            groom_positions=positions,
            bride_ascendant=asc,
            groom_ascendant=asc,
        )
        valid_verdicts = {
            "Highly Recommended", "Recommended", "Recommended with Remedies",
            "Acceptable", "Acceptable with Remedies", "Challenging",
            "Not Recommended",
        }
        assert report.overall_verdict in valid_verdicts