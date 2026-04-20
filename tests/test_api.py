"""Integration tests for the FastAPI app using the in-process TestClient."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    # Point the app at a throwaway SQLite file before importing it so the
    # database bootstrap uses the isolated location.
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    os.environ["COGNEXA_DATABASE_URL"] = f"sqlite+aiosqlite:///{tmp.name}"
    os.environ["COGNEXA_HEADLESS"] = "true"

    # Force a fresh import so the new env vars are picked up.
    for mod in list(
        m
        for m in list(__import__("sys").modules)
        if m.startswith("backend")
    ):
        del __import__("sys").modules[mod]

    from backend.main import app  # noqa: WPS433 (local import by design)

    with TestClient(app) as c:
        yield c

    try:
        os.unlink(tmp.name)
    except OSError:
        pass


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_parse_endpoint(client: TestClient) -> None:
    resp = client.get(
        "/api/parse", params={"command": "find cheapest laptop under 50000"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["action"] == "search"
    assert data["site"] == "amazon"
    assert data["price_max"] == 50000.0


def test_command_dry_run_roundtrip(client: TestClient) -> None:
    # Playwright isn't installed in CI so we expect dry-run=True and a
    # successful structured response.
    resp = client.post(
        "/api/commands",
        json={"command": "google best python web frameworks"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["parsed"]["site"] == "google"
    assert body["result"]["dry_run"] is True
    assert body["log_id"] > 0


def test_profile_crud(client: TestClient) -> None:
    payload = {
        "name": "Sanket Patil",
        "email": "sanket@example.com",
        "phone": "+910000000000",
    }
    resp = client.post("/api/profiles", json=payload)
    assert resp.status_code == 201
    profile = resp.json()
    assert profile["name"] == "Sanket Patil"

    # Duplicate email should 409.
    resp2 = client.post("/api/profiles", json=payload)
    assert resp2.status_code == 409

    listing = client.get("/api/profiles")
    assert listing.status_code == 200
    assert any(p["email"] == payload["email"] for p in listing.json())


def test_logs_endpoint(client: TestClient) -> None:
    resp = client.get("/api/logs")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
