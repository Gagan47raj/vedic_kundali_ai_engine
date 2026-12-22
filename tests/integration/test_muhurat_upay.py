"""Muhurat finder + Upay: engine rules and endpoints."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.api.v1.deps import get_current_user_id, get_muhurat_service, get_upay_service
from app.main import app
from app.services import muhurat_engine as M
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService
from app.services.remedies import collect_upay, format_upay_lines, upay_for_dosha
from app.services.sun_times import day_times
from app.services.timing_services import MuhuratService, UpayService

from tests.integration.test_pdf_full_report import PROFILE, _FakeProfileService

IDS = {"profile_id": "prof_1", "user_id": "usr_1"}


@pytest.fixture(scope="module", autouse=True)
def _ephemeris():
    from app.domain.ephemeris.adapter import configure_ephemeris_path
    configure_ephemeris_path(Path(__file__).resolve().parents[2] / "ephe")


class _Snaps:
    def __init__(self):
        ps = _FakeProfileService()
        self.cs, self.ds = ChartService(ps), DashaService(ps)

    async def get_or_build(self, *, profile_id, user_id):
        if profile_id != "prof_1":
            return None
        return SimpleNamespace(
            d1=await self.cs.get_d1_chart(**IDS),
            shadbala=await self.cs.get_shadbala(**IDS),
            doshas=await self.cs.get_doshas(**IDS),
            dasha_tree=await self.ds.get_dasha_tree(**IDS),
        )


# ---------------------------------------------------------------- unit

def test_sun_times_delhi_winter():
    t = day_times(date(2026, 12, 22), 28.61, 77.2, "Asia/Kolkata")
    assert 6 <= t.sunrise.hour <= 7 and 17 <= t.sunset.hour <= 17
    assert 9.5 < t.day_length.total_seconds() / 3600 < 10.5
    rs, re_ = t.rahu_kaal()
    assert t.sunrise <= rs < re_ <= t.sunset
    # Tuesday 22 Dec 2026: Rahu Kaal is the 7th eighth of the day
    assert abs((re_ - rs).total_seconds() - t.day_length.total_seconds() / 8) < 1


def test_tara_and_chandra_and_tithi_rules():
    assert M.tara_for(5, 5) == (1, "Janma")
    assert M.tara_for(0, 1)[1] == "Sampat"
    assert M.tara_for(0, 2)[1] == "Vipat"
    assert M.chandra_house(3, 3) == 1 and M.chandra_house(3, 2) == 12
    assert M.tithi_class(4)[1] == 0 and M.tithi_class(30)[1] == 0 and M.tithi_class(19)[1] == 0
    assert M.tithi_class(5)[1] == 15


def _run(event="business_start", a=date(2026, 12, 23), b=date(2027, 1, 22)):
    return M.find_muhurats(event_type=event, start_date=a, end_date=b, lat=28.61, lng=77.2,
                           tz="Asia/Kolkata", natal_moon_longitude=190.0)


def test_top_five_sorted_no_overlap_no_rahu_kaal():
    r = _run()
    w = r["windows"]
    assert len(w) == 5 and [x["score"] for x in w] == sorted((x["score"] for x in w), reverse=True)
    for x in w:
        s, e = datetime.fromisoformat(x["start_time"]), datetime.fromisoformat(x["end_time"])
        rs, re_ = (datetime.fromisoformat(x["rahu_kaal"][k]) for k in ("start", "end"))
        assert not (s < re_ and e > rs)
        assert 0 <= x["score"] <= 100 and x["chips"] and x["reason"]
    spans = sorted((x["start_time"], x["end_time"]) for x in w)
    assert all(spans[i][1] <= spans[i + 1][0] for i in range(4))
    assert len({x["date"] for x in w}) == 5  # spread over different days


def test_deterministic_and_short_range_fills():
    assert _run() == _run()
    one = _run(a=date(2026, 12, 24), b=date(2026, 12, 24))
    assert 1 <= len(one["windows"]) <= 5 and {x["date"] for x in one["windows"]} == {"2026-12-24"}


def test_event_types_differ_and_bad_input():
    assert _run("travel")["windows"] != _run("education")["windows"]
    with pytest.raises(ValueError):
        _run("wedding")
    with pytest.raises(ValueError):
        _run(a=date(2026, 1, 1), b=date(2026, 3, 1))


def test_upay_rules():
    out = collect_upay(
        doshas=[{"name": "Manglik Dosha", "severity": "high"}, {"name": "Grahan Dosha (Moon-Rahu)", "severity": "medium"}],
        shadbala_ratios={"SUN": 1.2, "MERCURY": 0.7, "VENUS": 0.9, "MARS": None},
        saturn_from_moon=1, dasha_lords={"MARS": [1, 8]},
    )
    keys = [(i["trigger"]["type"], i["trigger"]["key"]) for i in out["items"]]
    assert ("dosha", "Manglik Dosha") in keys and ("planet", "MERCURY") in keys
    assert ("planet", "SUN") not in keys and ("planet", "MARS") not in keys
    assert ("transit", "sade_sati") in keys and ("dasha", "MARS") in keys
    assert out["items"][0]["trigger"]["severity"] == "high"
    assert all(i["remedies"] for i in out["items"])
    assert upay_for_dosha("Guru Chandal Dosha (Jupiter-Ketu)")["label"] == "Guru Chandal Dosha"
    assert upay_for_dosha("Something else") is None
    assert format_upay_lines(out, 2) and out["disclaimer"]


# ---------------------------------------------------------------- API

@pytest.fixture
def client(monkeypatch):
    async def _noop(*a, **k):
        return None
    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda: None)
    ps, sn = _FakeProfileService(), _Snaps()
    app.dependency_overrides[get_muhurat_service] = lambda: MuhuratService(profile_service=ps, snapshot_service=sn)
    app.dependency_overrides[get_upay_service] = lambda: UpayService(profile_service=ps, snapshot_service=sn)
    app.dependency_overrides[get_current_user_id] = lambda: "usr_1"
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


def test_muhurat_endpoint(client):
    start = date.today().isoformat()
    body = {"event_type": "travel", "start_date": start, "end_date": "2099-01-01"}
    assert client.post("/api/v1/profile/prof_1/muhurat", json=body).status_code == 422  # too long
    from datetime import timedelta
    body = {"event_type": "travel", "start_date": start, "end_date": (date.today() + timedelta(days=10)).isoformat()}
    r = client.post("/api/v1/profile/prof_1/muhurat", json=body)
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["timezone"] == "Asia/Kolkata" and abs(j["lat"] - 28.6139) < 1e-6  # defaults to birth place
    assert 1 <= len(j["windows"]) <= 5
    assert client.post("/api/v1/profile/nope/muhurat", json=body).status_code == 404
    bad = dict(body, event_type="wedding")
    assert client.post("/api/v1/profile/prof_1/muhurat", json=bad).status_code == 422
    assert client.post("/api/v1/profile/prof_1/muhurat", json=dict(body, lat=10)).status_code == 422
    custom = client.post("/api/v1/profile/prof_1/muhurat", json=dict(body, lat=19.07, lng=72.87)).json()
    assert custom["lat"] == 19.07


def test_upay_endpoint(client):
    r = client.get("/api/v1/profile/prof_1/upay")
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["disclaimer"] and isinstance(j["items"], list)
    for it in j["items"]:
        assert it["remedies"] and it["trigger"]["type"] in {"dosha", "planet", "transit", "dasha"}
    assert client.get("/api/v1/profile/nope/upay").status_code == 404
