"""Tests for the FastAPI service."""
import pytest
from fastapi.testclient import TestClient

from api import main
from webapp.models import ModelStore


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    main.store = ModelStore(tmp_path_factory.mktemp("models"))
    with TestClient(main.app) as c:  # runs the startup that builds the models
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "models_ready": True}


def test_empty_body_uses_defaults(client):
    r = client.post("/predict", json={})
    assert r.status_code == 200 and 0 <= r.json()["percent"] <= 100


def test_risky_beats_safe(client):
    risky = client.post("/predict", json={"lead_time": 300, "special_requests": 0}).json()
    safe = client.post("/predict", json={
        "lead_time": 5, "special_requests": 3, "market_segment": "direct",
        "distribution_channel": "direct", "has_agent": 0, "is_repeat_guest": 1}).json()
    assert risky["percent"] > safe["percent"]


def test_range_error_is_422(client):
    assert client.post("/predict", json={"lead_time": -5}).status_code == 422


def test_unknown_choice_is_422(client):
    assert client.post("/predict", json={"country": "ZZZ"}).status_code == 422


@pytest.mark.parametrize("path", ["/summary", "/monthly", "/models/supervised",
                                  "/models/unsupervised", "/segments", "/options"])
def test_read_endpoints(client, path):
    assert client.get(path).status_code == 200


def test_segments_are_five(client):
    assert len(client.get("/segments").json()) == 5
