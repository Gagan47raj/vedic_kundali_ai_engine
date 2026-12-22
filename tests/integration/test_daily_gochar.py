"""Daily Gochar: snapshot rules, LLM parsing, once-per-day caching, endpoint."""

from __future__ import annotations

import asyncio
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.ai_engine.exceptions import LLMUnavailableError
from app.ai_engine.llm.base import LLMResponse
from app.api.v1.deps import get_current_user_id, get_daily_gochar_service
from app.domain.ephemeris.types import Graha, PlanetPosition
from app.main import app
from app.services import daily_gochar as G
from app.services.chart_service import ChartService
from app.services.daily_gochar_service import DailyGocharService
from app.services.dasha_service import DashaService

from tests.integration.test_pdf_full_report import _FakeProfileService

IDS = {"profile_id": "prof_1", "user_id": "usr_1"}
IST = ZoneInfo("Asia/Kolkata")

GOOD = {"en": {"headline": "Steady day for focus", "focus_area": "Work and routine matter most today.",
               "caution": "Do not rush big decisions.", "mantra_or_tip": "Take a short walk after lunch."},
        "hinglish": {"headline": "Focus ke liye steady din", "focus_area": "Aaj kaam aur routine par dhyan dein.",
                     "caution": "Bade faisle jaldi mein na lein.", "mantra_or_tip": "Lunch ke baad chhoti walk lein."}}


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
        return SimpleNamespace(d1=await self.cs.get_d1_chart(**IDS), dasha_tree=await self.ds.get_dasha_tree(**IDS))


class _MemRepo:
    def __init__(self):
        self.docs, self.upserts = {}, 0

    async def find(self, *, profile_id, user_id, day):
        return self.docs.get((profile_id, day))

    async def upsert(self, *, profile_id, user_id, day, doc):
        self.upserts += 1
        self.docs[(profile_id, day)] = {**doc, "profile_id": profile_id, "date": day}


class _LLM:
    def __init__(self, reply=None, fail=False, delay=0.0):
        self.reply, self.fail, self.delay, self.calls, self.kwargs = reply, fail, delay, 0, []

    async def generate(self, *, messages, temperature=None, max_tokens=None):
        self.calls += 1
        self.kwargs.append((messages, temperature, max_tokens))
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.fail:
            raise LLMUnavailableError("down")
        return LLMResponse(text=self.reply if self.reply is not None else json.dumps(GOOD),
                           provider="fake", model="fake", duration_ms=1.0)


def _svc(llm, repo=None):
    return DailyGocharService(repo=repo or _MemRepo(), profile_service=_FakeProfileService(),
                              snapshot_service=_Snaps(), llm=llm)


# ------------------------------------------------------------ snapshot rules

def _natal():
    spec = {"SUN": 100.0, "MOON": 40.0, "MARS": 200.0, "MERCURY": 110.0, "JUPITER": 250.0,
            "VENUS": 130.0, "SATURN": 300.0, "RAHU": 10.0, "KETU": 190.0}
    return {p: {"longitude": lon, "sign_index": int(lon // 30), "house": (int(lon // 30) - 0) % 12 + 1}
            for p, lon in spec.items()}


def _transit(**over):
    base = {"SUN": 255.0, "MOON": 41.5, "MARS": 5.0, "MERCURY": 260.0, "JUPITER": 70.0,
            "VENUS": 280.0, "SATURN": 330.0, "RAHU": 345.0, "KETU": 165.0}
    base.update(over)
    return {Graha[k]: PlanetPosition(longitude=v, latitude=0, distance=1, speed_longitude=-0.1 if k == "SATURN" else 1.0)
            for k, v in base.items()}


def _snap(**over):
    return G.build_snapshot(natal=_natal(), asc_sign=0, transit_positions=_transit(**over),
                            as_of=datetime(2026, 12, 22, 7, 10, tzinfo=IST), local_date=date(2026, 12, 22),
                            dasha={"mahadasha": "VENUS", "antardasha": "MERCURY"})


def test_moon_houses_and_balas():
    s = _snap()  # asc Aries, transit Moon 41.5 = Taurus -> 2nd house; natal Moon Taurus -> Moon 1st from natal Moon
    assert s["moon"]["house_from_lagna"] == 2 and s["moon"]["house_from_natal_moon"] == 1
    assert s["moon"]["chandrabala"] == "good" and s["moon"]["sign"] == "Taurus"
    assert s["panchang"]["vara"] == "Tuesday" and s["panchang"]["tithi_number"] >= 1
    assert _snap(MOON=250.0)["moon"]["house_from_natal_moon"] == 8  # Sagittarius is the 8th sign counted from Taurus
    assert _snap(MOON=250.0)["moon"]["chandrabala"] == "weak"
    assert [t["retrograde"] for t in s["transits"] if t["planet"] == "SATURN"] == [True]
    assert not any(t["retrograde"] for t in s["transits"] if t["planet"] in ("SUN", "MOON"))


def test_conjunctions_use_a_tight_orb_and_flag_returns():
    s = _snap()  # transit Moon 41.5 vs natal Moon 40.0 -> 1.5 deg
    c = [x for x in s["conjunctions"] if x["transit"] == "MOON" and x["natal"] == "MOON"][0]
    assert c["orb"] == 1.5 and c["return"] is True
    assert not any(x["orb"] > G.CONJ_ORB for x in s["conjunctions"])
    far = _snap(MOON=48.0)
    assert not any(x["transit"] == "MOON" and x["natal"] == "MOON" for x in far["conjunctions"])
    wrap = G.build_snapshot(natal={**_natal(), "RAHU": {"longitude": 359.0, "sign_index": 11, "house": 12}},
                            asc_sign=0, transit_positions=_transit(KETU=1.0, RAHU=1.5),
                            as_of=datetime(2026, 12, 22, 7, tzinfo=IST), local_date=date(2026, 12, 22), dasha={})
    assert any(x["transit"] == "RAHU" and x["natal"] == "RAHU" and x["orb"] == 2.5 for x in wrap["conjunctions"])  # across 0 deg


def test_aspects_mars_jupiter_saturn():
    s = _snap()
    # transit Saturn at Pisces (330): 3rd -> Taurus (natal Moon), 7th -> Virgo, 10th -> Sagittarius (natal Jupiter)
    sat = {(a["to"], a["aspect"]) for a in s["aspects"] if a["from"] == "SATURN"}
    assert ("MOON", "3rd aspect") in sat and ("JUPITER", "10th aspect") in sat
    # transit Mars Aries (5): 8th -> Scorpio (natal Ketu 190 is Libra, none), 7th -> Libra (natal Mars+Ketu)
    mars = {(a["to"], a["aspect"]) for a in s["aspects"] if a["from"] == "MARS"}
    assert ("MARS", "7th aspect") in mars and ("KETU", "7th aspect") in mars
    # with a Libra lagna, transit Mars (Aries) aspects it with its 7th
    asc = G.build_snapshot(natal=_natal(), asc_sign=6, transit_positions=_transit(),  # Libra lagna
                           as_of=datetime(2026, 12, 22, 7, tzinfo=IST), local_date=date(2026, 12, 22), dasha={})
    assert any(a["to"] == "LAGNA" and a["from"] == "MARS" for a in asc["aspects"])


def test_snapshot_is_deterministic_and_llm_input_small():
    assert _snap() == _snap()
    assert len(json.dumps(G.compact_for_llm(_snap()))) < 2500
    assert 1 <= len(_snap()["highlights"]) <= 6


# ------------------------------------------------------------ LLM parsing

def test_parse_llm_variants():
    assert G.parse_llm(json.dumps(GOOD)) == GOOD
    assert G.parse_llm("Sure!\n```json\n" + json.dumps(GOOD) + "\n```") == GOOD
    dev = json.loads(json.dumps(GOOD)); dev["hinglish"]["headline"] = "आज का दिन अच्छा"
    assert set(G.parse_llm(json.dumps(dev))) == {"en"}               # Devanagari rejected, English kept
    loop = json.loads(json.dumps(GOOD)); loop["en"]["caution"] = "be calm " * 12
    assert "en" not in (G.parse_llm(json.dumps(loop)) or {})
    long = json.loads(json.dumps(GOOD)); long["en"]["headline"] = "x" * 200
    assert "en" not in (G.parse_llm(json.dumps(long)) or {})
    for bad in ("", "no json", "{broken", "[1,2]", json.dumps({"en": {"headline": "only"}})):
        assert G.parse_llm(bad) is None


def test_fallback_has_all_fields_in_both_languages():
    fb = G.fallback_insight(_snap())
    for lang in ("en", "hinglish"):
        assert all(fb[lang][f] for f in G.FIELDS)
    assert not G.DEVANAGARI.search(" ".join(fb["hinglish"].values()))


# ------------------------------------------------------------ service / cache

NOW = datetime(2026, 12, 22, 9, 0, tzinfo=IST)


def test_llm_called_once_per_day_then_cached():
    llm, repo = _LLM(), _MemRepo()
    svc = _svc(llm, repo)
    a = asyncio.run(svc.get(**IDS, now=NOW))
    b = asyncio.run(svc.get(**IDS, now=NOW + timedelta(hours=8)))
    assert llm.calls == 1 and repo.upserts == 1 and a == b
    assert a.insight_source == "llm" and a.insight.en.headline == GOOD["en"]["headline"]
    assert a.insight.hinglish.source == "llm" and a.date == "2026-12-22" and a.timezone == "Asia/Kolkata"
    msgs, temp, max_tokens = llm.kwargs[0]
    assert 0.2 <= temp <= 0.3 and max_tokens <= 600
    facts = json.loads(msgs[1]["content"].split("FACTS:\n")[1])
    assert facts["moon"]["house_from_lagna"] == a.moon.house_from_lagna and "highlights" not in facts
    asyncio.run(svc.get(**IDS, now=NOW + timedelta(days=1)))          # next local day -> a new card
    assert llm.calls == 2 and repo.upserts == 2


def test_concurrent_requests_share_one_llm_call():
    llm = _LLM(delay=0.05)
    svc = _svc(llm)

    async def run():
        return await asyncio.gather(*(svc.get(**IDS, now=NOW) for _ in range(5)))

    res = asyncio.run(run())
    assert llm.calls == 1 and all(r == res[0] for r in res)


def test_llm_failure_uses_template_and_retries_after_15_minutes():
    llm, repo = _LLM(fail=True), _MemRepo()
    svc = _svc(llm, repo)
    r = asyncio.run(svc.get(**IDS, now=NOW))
    assert r.insight_source == "template" and r.insight.en.source == "template" and r.insight.en.headline
    asyncio.run(svc.get(**IDS, now=NOW + timedelta(minutes=5)))       # still cooling down
    assert llm.calls == 1
    llm.fail = False
    r2 = asyncio.run(svc.get(**IDS, now=NOW + timedelta(minutes=16)))  # retry now succeeds
    assert llm.calls == 2 and r2.insight_source == "llm"
    asyncio.run(svc.get(**IDS, now=NOW + timedelta(minutes=40)))
    assert llm.calls == 2                                              # success is final for the day


def test_garbage_reply_and_disabled_llm_fall_back():
    for llm in (_LLM(reply="I cannot do that"), None):
        r = asyncio.run(_svc(llm).get(**IDS, now=NOW))
        assert r.insight_source == "template" and r.insight.hinglish.headline


def test_partial_llm_reply_keeps_english_and_templates_hinglish():
    dev = json.loads(json.dumps(GOOD)); dev["hinglish"]["caution"] = "सावधान रहें"
    r = asyncio.run(_svc(_LLM(reply=json.dumps(dev))).get(**IDS, now=NOW))
    assert r.insight_source == "llm" and r.insight.en.source == "llm" and r.insight.hinglish.source == "template"


def test_birth_change_invalidates_cache():
    llm, repo = _LLM(), _MemRepo()
    svc = _svc(llm, repo)
    asyncio.run(svc.get(**IDS, now=NOW))
    repo.docs[("prof_1", "2026-12-22")]["birth_fingerprint"] = "old"
    asyncio.run(svc.get(**IDS, now=NOW))
    assert llm.calls == 2


def test_unknown_profile():
    from app.services.timing_services import TimingNotFound
    with pytest.raises(TimingNotFound):
        asyncio.run(_svc(_LLM()).get(profile_id="nope", user_id="usr_1", now=NOW))


# ------------------------------------------------------------ API

@pytest.fixture
def client(monkeypatch):
    async def _noop(*a, **k):
        return None
    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda: None)
    svc = _svc(_LLM())
    app.dependency_overrides[get_daily_gochar_service] = lambda: svc
    app.dependency_overrides[get_current_user_id] = lambda: "usr_1"
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


def test_endpoint(client):
    r = client.get("/api/v1/profile/prof_1/daily-gochar")
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["panchang"]["vara"] and 1 <= j["moon"]["house_from_lagna"] <= 12
    assert set(j["insight"]) == {"en", "hinglish"} and len(j["transits"]) == 9
    assert j["ask_ai"]["context"]["type"] == "daily_gochar" and len(json.dumps(j["ask_ai"]["context"])) < 2500
    assert client.get("/api/v1/profile/x/daily-gochar").status_code == 404
