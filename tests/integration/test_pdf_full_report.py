"""The PDF endpoint must contain every section the app shows."""

from datetime import date, datetime, time, timezone
from io import BytesIO

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.api.v1.deps import get_current_user_id, get_profile_service
from app.main import app
from app.schemas.profile import ProfileResponse

PROFILE = ProfileResponse(
    id="prof_1",
    user_id="usr_1",
    name="Gagan Rajput",
    date_of_birth=date(1995, 8, 15),
    time_of_birth=time(10, 30),
    place_of_birth="Delhi, India",
    latitude=28.6139,
    longitude=77.2090,
    timezone="Asia/Kolkata",
    utc_birth_datetime=datetime(1995, 8, 15, 5, 0, tzinfo=timezone.utc),
    created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    updated_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
)


class _FakeProfileService:
    async def get_profile(self, *, profile_id, user_id):
        return PROFILE if profile_id == "prof_1" and user_id == "usr_1" else None


@pytest.fixture
def client(monkeypatch):
    async def _noop(*a, **k):
        return None

    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda: None)
    app.dependency_overrides[get_profile_service] = lambda: _FakeProfileService()
    app.dependency_overrides[get_current_user_id] = lambda: "usr_1"
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


def _text(pdf: bytes) -> tuple[int, str]:
    pypdf = pytest.importorskip("pypdf")
    reader = pypdf.PdfReader(BytesIO(pdf))
    return len(reader.pages), "\n".join(p.extract_text() for p in reader.pages)


def test_full_pdf_contains_every_section(client) -> None:
    res = client.get("/api/v1/charts/prof_1/pdf")
    assert res.status_code == 200, res.text
    assert res.headers["content-type"] == "application/pdf"
    assert "kundali_Gagan_Rajput.pdf" in res.headers["content-disposition"]
    assert res.content.startswith(b"%PDF")

    pages, text = _text(res.content)
    assert pages >= 12  # the old report was ~4 pages
    for expected in (
        "Birth Details", "Gagan Rajput", "Birth Panchanga",
        "North Indian", "South Indian", "Planetary Positions",
        "Dignity Details", "Planetary States", "House Strength",
        "Conjunctions", "Planetary Aspects", "Yogas", "Doshas",
        "Planetary Strength", "Shadbala", "Vimsopaka",
        "Sarvashtakavarga", "Bhinnashtakavarga", "Shodhya Pinda",
        "Divisional Charts", "D9", "D60",
        "Vimshottari Dasha", "Antardasha Periods", "Transits",
    ):
        assert expected in text, f"missing section: {expected}"


def test_unknown_profile_is_404(client) -> None:
    assert client.get("/api/v1/charts/nope/pdf").status_code == 404


def test_one_failing_source_does_not_break_pdf(client, monkeypatch) -> None:
    from app.services.chart_service import ChartService

    async def boom(self, **kwargs):
        raise RuntimeError("yoga engine exploded")

    monkeypatch.setattr(ChartService, "get_yogas", boom)
    res = client.get("/api/v1/charts/prof_1/pdf")
    assert res.status_code == 200
    pages, text = _text(res.content)
    assert "Planetary Positions" in text and "Vimshottari Dasha" in text
    assert "Total yogas found" not in text
