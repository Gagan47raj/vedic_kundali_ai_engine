"""Career alignment: deterministic engine, cache rules, endpoint."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.api.v1.deps import get_career_service, get_current_user_id
from app.main import app
from app.services.career_checker import build_career_alignment
from app.services.career_service import CareerService
from app.services.chart_service import ChartService
from app.services.dasha_service import DashaService

from tests.integration.test_pdf_full_report import PROFILE, _FakeProfileService

IDS = {"profile_id": "prof_1", "user_id": "usr_1"}


class _MemRepo:
    def __init__(self):
        self.doc, self.upserts = None, 0

    async def find(self, *, profile_id, user_id):
        return self.doc

    async def upsert(self, *, profile_id, user_id, data, birth_fingerprint, engine_version, dasha_key):
        self.upserts += 1
        self.doc = {"profile_id": profile_id, "engine_version": engine_version,
                    "birth_fingerprint": birth_fingerprint, "dasha_key": dasha_key, "data": data}


class _Snaps:
    def __init__(self):
        ps = _FakeProfileService()
        self.cs, self.ds = ChartService(ps), DashaService(ps)

    async def get_or_build(self, *, profile_id, user_id):
        if profile_id != "prof_1":
            return None
        return SimpleNamespace(
            d1=await self.cs.get_d1_chart(**IDS),
            divisional={"D10": await self.cs.get_divisional_chart(chart_type="d10", **IDS)},
            ashtakavarga=await self.cs.get_ashtakavarga_sav(**IDS),
            shadbala=await self.cs.get_shadbala(**IDS),
            dasha_tree=await self.ds.get_dasha_tree(**IDS),
        )


@pytest.fixture(scope="module", autouse=True)
def _ephemeris():
    from app.domain.ephemeris.adapter import configure_ephemeris_path
    configure_ephemeris_path(Path(__file__).resolve().parents[2] / "ephe")


@pytest.fixture(scope="module")
def doc():
    async def make():
        s = await _Snaps().get_or_build(**IDS)
        return build_career_alignment(
            profile_id="prof_1", d1=s.d1, d10=s.divisional["D10"], sav=s.ashtakavarga,
            shadbala=s.shadbala, dasha_tree=s.dasha_tree,
            now=datetime(2026, 12, 21, tzinfo=timezone.utc))
    return asyncio.run(make())


def test_scores_normalised_and_primary_is_top(doc):
    sc = doc["scores"]
    vals = [sc["job_score"], sc["business_score"], sc["freelance_score"]]
    assert abs(sum(vals) - 100.0) < 0.05
    top = {"job": sc["job_score"], "business": sc["business_score"], "freelance": sc["freelance_score"]}
    assert doc["primary_recommendation"] == max(top, key=top.get)
    assert all(0 <= v <= 100 for v in doc["strength"].values())


def test_cites_exact_houses_planets_bindus(doc):
    assert [r["house"] for r in doc["sav"]] == [6, 7, 10, 11]
    assert all(isinstance(r["bindus"], int) for r in doc["sav"])
    joined = " ".join(doc["reasons"]["job"])
    assert "6th house" in joined and "Saturn" in joined and "bindus" in joined
    assert "7th house" in " ".join(doc["reasons"]["business"])
    assert "3rd house" in " ".join(doc["reasons"]["freelance"])


def test_d10_dasha_and_domains(doc):
    assert doc["dashamsha"]["available"] is True
    assert doc["dashamsha"]["tenth_lord"]
    assert doc["dasha"]["mahadasha"] and doc["dasha"]["antardasha"]
    assert 1 <= len(doc["domains"]) <= 5
    assert doc["domains"][0]["weight"] == 100


def test_deterministic_and_small_ask_ai(doc):
    import json
    async def again():
        s = await _Snaps().get_or_build(**IDS)
        return build_career_alignment(
            profile_id="prof_1", d1=s.d1, d10=s.divisional["D10"], sav=s.ashtakavarga,
            shadbala=s.shadbala, dasha_tree=s.dasha_tree,
            now=datetime(2026, 12, 21, tzinfo=timezone.utc))
    assert asyncio.run(again()) == doc
    assert len(json.dumps(doc["ask_ai"]["context"])) < 2000


@pytest.fixture
def env(monkeypatch):
    async def _noop(*a, **k):
        return None
    monkeypatch.setattr(main_module, "connect_to_mongo", _noop)
    monkeypatch.setattr(main_module, "ensure_indexes", _noop)
    monkeypatch.setattr(main_module, "close_mongo_connection", _noop)
    monkeypatch.setattr(main_module, "get_database", lambda: None)
    repo = _MemRepo()
    svc = CareerService(repo=repo, profile_service=_FakeProfileService(), snapshot_service=_Snaps())
    app.dependency_overrides[get_career_service] = lambda: svc
    app.dependency_overrides[get_current_user_id] = lambda: "usr_1"
    with TestClient(app) as c:
        yield c, repo
    app.dependency_overrides.clear()


def test_endpoint_caches_and_refreshes(env):
    c, repo = env
    r1 = c.get("/api/v1/profile/prof_1/career-alignment")
    assert r1.status_code == 200, r1.text
    r2 = c.get("/api/v1/profile/prof_1/career-alignment")
    assert r2.json() == r1.json() and repo.upserts == 1
    c.get("/api/v1/profile/prof_1/career-alignment?refresh=true")
    assert repo.upserts == 2


def test_dasha_change_rebuilds(env):
    c, repo = env
    c.get("/api/v1/profile/prof_1/career-alignment")
    repo.doc["dasha_key"] = "OLD/OLD"
    c.get("/api/v1/profile/prof_1/career-alignment")
    assert repo.upserts == 2


def test_unknown_profile_404(env):
    c, _ = env
    assert c.get("/api/v1/profile/nope/career-alignment").status_code == 404
