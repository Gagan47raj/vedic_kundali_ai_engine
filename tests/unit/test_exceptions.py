"""Unit tests for global exception handlers and request ID propagation."""

import os
from unittest.mock import patch

from app.main import app
from fastapi.testclient import TestClient
from pydantic import BaseModel


# Override the lifespan so tests don't need a real MongoDB.
@patch.dict(os.environ, {"MONGODB_URI": "mongodb://unused:27017"}, clear=False)
def _client() -> TestClient:
    # Patch connect_to_mongo at import site in main.
    with (
        patch("app.main.connect_to_mongo", return_value=None),
        patch("app.main.close_mongo_connection", return_value=None),
    ):
        return TestClient(app, raise_server_exceptions=False)


def test_validation_error_shape() -> None:
    client = _client()

    class Body(BaseModel):
        name: str
        age: int

    # Add a temporary route that accepts the model.
    @app.post("/_test_validation")
    async def _validate(body: Body) -> dict:
        return {"ok": True}

    response = client.post("/_test_validation", json={"name": "Gagan"})

    assert response.status_code == 422

    body = response.json()

    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "age" in body["error"]["message"]
    assert response.headers["X-Request-ID"]
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]


def test_unhandled_exception_returns_500_envelope() -> None:
    client = _client()

    @app.get("/_test_unhandled")
    async def _raise() -> None:
        raise ValueError("internal secret that must not leak")

    response = client.get("/_test_unhandled")

    assert response.status_code == 500

    body = response.json()

    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "internal secret" not in body["error"]["message"]
    assert "unexpected" in body["error"]["message"].lower()
