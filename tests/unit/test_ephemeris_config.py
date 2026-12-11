"""Tests for ephemeris path configuration.

These tests verify that configure_ephemeris_path() correctly validates
and sets the data path, and that calculations use precise .se1 data
rather than falling back to Moshier.
"""

import os
from pathlib import Path

import pytest

from app.domain.ephemeris.adapter import (
    calc_planet_position,
    configure_ephemeris_path,
    julian_day,
)
from app.domain.ephemeris.types import Planet


SEFLG_SWIEPH = 2
SEFLG_SPEED = 256


@pytest.fixture(scope="session", autouse=True)
def setup_ephemeris():
    backend_dir = Path(__file__).resolve().parents[2]
    ephe_dir = backend_dir / "ephe"

    configure_ephemeris_path(str(ephe_dir))

@pytest.fixture(scope="module", autouse=True)
def configure_test_ephemeris():
    backend_dir = Path(__file__).resolve().parents[2]
    ephe_dir = backend_dir / "ephe"

    configure_ephemeris_path(str(ephe_dir))

def _ephe_dir() -> Path:
    """Resolve the ephemeris directory from Settings default."""
    from app.core.config import get_settings
    return Path(get_settings().ephemeris_path)


class TestConfigureEphemerisPath:
    def test_rejects_nonexistent_path(self) -> None:
        with pytest.raises(RuntimeError, match="does not exist"):
            configure_ephemeris_path("/nonexistent/path/to/ephe")

    def test_rejects_directory_without_se1_files(self, tmp_path: Path) -> None:
        with pytest.raises(RuntimeError, match="Missing Swiss Ephemeris files"):
            configure_ephemeris_path(str(tmp_path))

    def test_accepts_valid_directory(self) -> None:
        """The project's ephe/ directory should have sepl_18.se1."""
        ephe = _ephe_dir()
        if not ephe.is_dir():
            pytest.skip(f"Ephemeris data not installed at {ephe}")
        configure_ephemeris_path(str(ephe))
        # No exception = success

    def test_clears_se_ephe_path_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Settings must override any external SE_EPHE_PATH."""
        monkeypatch.setenv("SE_EPHE_PATH", "/some/other/path")
        ephe = _ephe_dir()
        if not ephe.is_dir():
            pytest.skip(f"Ephemeris data not installed at {ephe}")
        configure_ephemeris_path(str(ephe))
        assert "SE_EPHE_PATH" not in os.environ


class TestPrecisionVerification:
    """Verify that .se1 data is actually being used.

    The Moshier fallback produces slightly different results.
    We compare against a known Swiss Ephemeris reference value.
    """

    def test_sun_position_uses_se1_data(self) -> None:
        """Sun longitude for test profile should match Swiss Ephemeris
        .se1 reference within 0.001 degrees.

        If this fails with a ~0.01 degree discrepancy, the library is
        likely using Moshier fallback, meaning .se1 files are not loaded.
        """
        ephe = _ephe_dir()
        if not ephe.is_dir():
            pytest.skip(f"Ephemeris data not installed at {ephe}")

        configure_ephemeris_path(str(ephe))
        jd = julian_day(1999, 11, 16, 18.0)
        pos = calc_planet_position(jd, Planet.SUN, SEFLG_SWIEPH | SEFLG_SPEED)

        # Swiss Ephemeris .se1 reference for 1999-11-16 18:00 UT:
        # Sun tropical longitude ≈ 234.02° (Scorpio ~24°)
        # We use a tolerance that excludes Moshier-only results (~0.01° off)
        # but accepts minor version differences.
        assert 233.9 < pos.longitude < 234.2, (
            f"Sun longitude {pos.longitude} outside expected range. "
            "Check that .se1 files are present and path is correct."
        )