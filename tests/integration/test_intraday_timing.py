"""Hora + Choghadiya: engine rules and endpoint."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.api.v1.deps import get_current_user_id, get_intraday_service
from app.main import app
from app.services import intraday_timing as T
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService
from app.services.sun_times import day_times
from app.services.timing_services import IntradayService

from tests.integration.test_pdf_full_report import _FakeProfileService

IDS = {"profile_id": "prof_1", "user_id": "usr_1"}
IST = ZoneInfo("Asia/Kolkata")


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
        return SimpleNamespace(d1=await self.cs.get_d1_chart(**IDS),
                               dasha_tree=await self.ds.get_dasha_tree(**IDS))


def _day(d):
    return day_times(d, 28.61, 77.2, "Asia/Kolkata")


def _personal():
    return T.Personal(lagna_lord="MERCURY", maha="VENUS", antar="MERCURY",
                      owned={"MERCURY": [1, 10], "VENUS": [5, 12], "MARS": [3, 8], "SATURN": [6, 7],
                             "JUPITER": [2, 11], "SUN": [12], "MOON": [11]})


# ---------------------------------------------------------------- rules

def test_hora_sequence_and_counts():
    d = _day(date(2026, 12, 20))  # a Sunday
    h = T.build_horas(d)
    assert len(h) == 24 and sum(x["period"] == "day" for x in h) == 12
    assert [x["lord"] for x in h[:7]] == ["SUN", "VENUS", "MERCURY", "MOON", "SATURN", "JUPITER", "MARS"]
    near = lambda a, b: abs((a - b).total_seconds()) < 1  # noqa: E731
    assert h[0]["start"] == d.sunrise and near(h[11]["end"], d.sunset) and near(h[23]["end"], d.next_sunrise)
    # the next day's first hora continues the chain from the 25th slot: Mon -> Moon
    assert T.build_horas(_day(date(2026, 12, 21)))[0]["lord"] == "MOON"
    assert all(h[i]["end"] == h[i + 1]["start"] for i in range(23))


@pytest.mark.parametrize("wd_date,day_first,night_first", [
    (date(2026, 12, 20), "Udveg", "Shubh"),    # Sunday
    (date(2026, 12, 21), "Amrit", "Rog"),      # Monday
    (date(2026, 12, 22), "Rog", "Kaal"),       # Tuesday
    (date(2026, 12, 23), "Labh", "Char"),      # Wednesday
    (date(2026, 12, 24), "Shubh", "Amrit"),    # Thursday
    (date(2026, 12, 25), "Char", "Udveg"),     # Friday
    (date(2026, 12, 26), "Kaal", "Labh"),      # Saturday
])
def test_choghadiya_weekday_tables(wd_date, day_first, night_first):
    c = T.build_choghadiyas(_day(wd_date))
    assert len(c) == 16
    assert c[0]["name"] == day_first and c[8]["name"] == night_first
    assert c[0]["name"] == c[7]["name"] and c[8]["name"] == c[15]["name"]  # 8th repeats the 1st


def test_monday_full_day_sequence():
    c = T.build_choghadiyas(_day(date(2026, 12, 21)))
    assert [x["name"] for x in c[:8]] == ["Amrit", "Kaal", "Shubh", "Rog", "Udveg", "Char", "Labh", "Amrit"]
    assert [x["name"] for x in c[8:]] == ["Rog", "Kaal", "Labh", "Udveg", "Shubh", "Amrit", "Char", "Rog"]


def test_personal_scoring_and_functional():
    p = _personal()
    assert p.functional("VENUS") == "benefic" and p.functional("MARS") == "malefic"
    assert p.functional("SATURN") == "malefic" and p.functional("MOON") == "malefic"
    s, why = p.score("MERCURY")     # antar + lagna lord + (owns 1) benefic
    assert s == 3 + 2 + 2 and "your Lagna lord" in why
    assert p.score("VENUS")[0] == 2 + 2   # maha + benefic
    assert p.score("MARS")[0] == -2
    assert T._hora_rating(7) == "Best" and T._hora_rating(2) == "Good"
    assert T._hora_rating(0) == "Neutral" and T._hora_rating(-2) == "Avoid"


def _doc(now_local):
    d = _day(date(2026, 12, 22))
    return T.build_intraday(day=d, personal=_personal(), now=now_local, prev_day=_day(date(2026, 12, 21)))


def test_document_structure_current_and_rahu():
    now = datetime(2026, 12, 22, 11, 0, tzinfo=IST)
    doc = _doc(now)
    assert len(doc["horas"]) == 24 and len(doc["choghadiyas"]) == 16
    assert sum(h["current"] for h in doc["horas"]) == 1 and sum(c["current"] for c in doc["choghadiyas"]) == 1
    cur = doc["current_slot"]
    assert cur["hora"]["start"] <= now.isoformat() < cur["hora"]["end"]
    assert cur["choghadiya"]["start"] <= now.isoformat() < cur["choghadiya"]["end"]
    rk = doc["rahu_kaal"]
    for s in doc["horas"] + doc["choghadiyas"]:
        assert s["rating"] in T.RATINGS
        if s["rahu_kaal"]:
            assert s["rating"] in ("Neutral", "Avoid")
    assert any(s["rahu_kaal"] for s in doc["horas"])
    for k in ("meetings", "deep_work", "tough_conversations"):
        w = doc["best_windows_today"][k]
        assert w and w["end"] > now.isoformat()   # only upcoming windows today
        assert not (rk["start"] <= w["start"] < rk["end"])


def test_before_sunrise_uses_previous_night():
    doc = _doc(datetime(2026, 12, 22, 3, 0, tzinfo=IST))
    cur = doc["current_slot"]
    assert cur["hora"] and cur["hora"]["period"] == "night"
    now = datetime(2026, 12, 22, 3, 0, tzinfo=IST)
    assert cur["hora"]["start"] <= now.isoformat() < cur["hora"]["end"]
    assert cur["choghadiya"]["start"] <= now.isoformat() < cur["choghadiya"]["end"]
    assert not any(h["current"] for h in doc["horas"])


def test_other_date_has_no_current_slot():
    doc = _doc(datetime(2027, 3, 1, 12, 0, tzinfo=IST))
    assert doc["current_slot"] == {"hora": None, "choghadiya": None}


def test_deterministic():
    now = datetime(2026, 12, 22, 11, 0, tzinfo=IST)
    assert _doc(now) == _doc(now)


# ---------------------------------------------------------------- API

@pytest.fixture
def client(monkeypatch):
    async def _noop(*a, **k):
        return None
    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda: None)
    svc = IntradayService(profile_service=_FakeProfileService(), snapshot_service=_Snaps())
    app.dependency_overrides[get_intraday_service] = lambda: svc
    app.dependency_overrides[get_current_user_id] = lambda: "usr_1"
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


def test_endpoint(client):
    r = client.get("/api/v1/profile/prof_1/intraday-timing?date=2026-12-22")
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["date"] == "2026-12-22" and j["weekday"] == "Tuesday" and j["timezone"] == "Asia/Kolkata"
    assert len(j["horas"]) == 24 and len(j["choghadiyas"]) == 16
    assert j["personal"]["lagna_lord"] and j["personal"]["mahadasha"]
    assert abs(j["lat"] - 28.6139) < 1e-6
    # today (no date) works and mumbai coordinates are honoured
    assert client.get("/api/v1/profile/prof_1/intraday-timing").status_code == 200
    m = client.get("/api/v1/profile/prof_1/intraday-timing?date=2026-12-22&lat=19.07&lng=72.87").json()
    assert m["lat"] == 19.07 and m["sunrise"] != j["sunrise"]
    assert client.get("/api/v1/profile/prof_1/intraday-timing?lat=10").status_code == 422
    assert client.get("/api/v1/profile/prof_1/intraday-timing?date=nope").status_code == 422
    assert client.get("/api/v1/profile/x/intraday-timing").status_code == 404


def test_best_windows_are_sensible_times():
    for hh in (6, 9, 14, 19):
        doc = _doc(datetime(2026, 12, 22, hh, 0, tzinfo=IST))
        d = _day(date(2026, 12, 22))
        for k in ("meetings", "tough_conversations"):
            w = doc["best_windows_today"][k]
            if w:  # daytime only
                assert d.sunrise.isoformat() <= w["start"] < d.sunset.isoformat()
        w = doc["best_windows_today"]["deep_work"]
        if w:
            assert datetime.fromisoformat(w["start"]).hour < 22
