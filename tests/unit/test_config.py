"""Unit tests for Settings loading and defaults."""

import os
from unittest.mock import patch

import pytest
from app.core.config import Settings, get_settings
from pydantic import ValidationError


def test_settings_defaults() -> None:
    """Settings should apply documented defaults when only required vars are set."""
    with patch.dict(os.environ, {"MONGODB_URI": "mongodb://test:27017"}, clear=True):
        settings = Settings()
        assert settings.mongodb_uri == "mongodb://test:27017"
        assert settings.mongodb_db_name == "vedic_kundali"
        assert settings.app_version == "0.1.0"


def test_settings_missing_required_uri() -> None:
    """Settings must reject a missing MONGODB_URI."""
    with patch.dict(os.environ, {}, clear=True), pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_get_settings_is_cached() -> None:
    """get_settings() must return the same instance on repeated calls."""
    with patch.dict(os.environ, {"MONGODB_URI": "mongodb://cached:27017"}, clear=True):
        get_settings.cache_clear()
        first = get_settings()
        second = get_settings()
        assert first is second
        get_settings.cache_clear()
