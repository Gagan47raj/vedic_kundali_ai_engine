"""Tests for access log middleware."""

import json
import logging
from io import StringIO

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.access_log import AccessLogMiddleware


@pytest.fixture
def app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(AccessLogMiddleware)

    @app.get("/test")
    async def test_endpoint() -> dict:
        return {"status": "ok"}

    @app.get("/fail")
    async def fail_endpoint() -> dict:
        raise RuntimeError("intentional failure")

    return app


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


class TestAccessLog:
    def test_successful_request_logged(self, client, caplog) -> None:
        with caplog.at_level(logging.INFO, logger="app.access"):
            response = client.get("/test")
        assert response.status_code == 200
        assert len(caplog.records) >= 1
        record = caplog.records[-1]
        assert record.message == "request"
        assert record.method == "GET"
        assert record.path == "/test"
        assert record.status_code == 200
        assert record.duration_ms >= 0

    def test_failed_request_logged(self, client, caplog) -> None:
        with caplog.at_level(logging.ERROR, logger="app.access"):
            response = client.get("/fail")
        assert response.status_code == 500
        assert len(caplog.records) >= 1
        record = caplog.records[-1]
        assert record.message == "request_failed"
        assert record.method == "GET"
        assert record.path == "/fail"

    def test_request_id_present(self, client, caplog) -> None:
        with caplog.at_level(logging.INFO, logger="app.access"):
            client.get("/test")
        record = caplog.records[-1]
        # request_id may be None if RequestIdMiddleware is not added;
        # the field must exist.
        assert hasattr(record, "request_id")