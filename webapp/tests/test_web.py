"""Tests for the website: every page loads, the API validates input and predictions are sane."""
import pytest

from webapp import content, create_app, models
from webapp.models import DEFAULT_BOOKING, ModelStore

PAGES = ["/", "/explore", "/data", "/eda", "/supervised", "/unsupervised", "/predict", "/team"]
GOOD = dict(DEFAULT_BOOKING, arrival_date="2017-08-15")


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    s = ModelStore(tmp_path_factory.mktemp("models"))
    s.ensure()
    return s


@pytest.fixture()
def client(store):
    return create_app(store).test_client()


@pytest.fixture()
def cold_client(tmp_path):
    return create_app(ModelStore(tmp_path)).test_client()


@pytest.mark.parametrize("url", PAGES)
def test_every_page_loads(client, url):
    r = client.get(url)
    assert r.status_code == 200 and b"Booking Insights" in r.data


def test_unknown_page_is_a_friendly_404(client):
    r = client.get("/nope")
    assert r.status_code == 404 and b"Page not found" in r.data


def test_pages_work_before_models_are_built(cold_client):
    assert cold_client.get("/predict").status_code == 200
    assert cold_client.post("/api/predict", json=GOOD).status_code == 503
    assert cold_client.get("/healthz").get_json()["models_ready"] is False


def test_chart_route_only_serves_known_png_files(client):
    assert client.get("/charts/eda/01_overview.png").status_code == 200
    assert client.get("/charts/eda/../../README.md").status_code == 404
    assert client.get("/charts/secrets/x.png").status_code == 404
    assert client.get("/charts/eda/notes.txt").status_code == 404


def test_predict_returns_a_probability_and_segment(client):
    body = client.post("/api/predict", json=GOOD).get_json()
    assert body["ok"] and 0 <= body["result"]["percent"] <= 100
    assert body["result"]["risk"] in ("Low", "Medium", "High")
    assert body["result"]["segment"]["name"]


def test_risky_booking_scores_higher_than_safe_one(client):
    risky = dict(GOOD, lead_time=300, special_requests=0)
    safe = dict(GOOD, lead_time=5, special_requests=3, market_segment="direct",
                distribution_channel="direct", has_agent=0, is_repeat_guest=1)
    p = lambda v: client.post("/api/predict", json=v).get_json()["result"]["percent"]  # noqa: E731
    assert p(risky) > p(safe)


def test_form_encoded_post_works_too(client):
    assert client.post("/api/predict", data=GOOD).get_json()["ok"]


@pytest.mark.parametrize("field,value", [("lead_time", -3), ("adults", "x"), ("country", "ZZZ"),
                                         ("arrival_date", "tomorrow")])
def test_bad_input_returns_field_errors(client, field, value):
    r = client.post("/api/predict", json=dict(GOOD, **{field: value}))
    assert r.status_code == 400 and field in r.get_json()["errors"]


def test_what_if_options_are_listed(client):
    what = client.post("/api/predict", json=GOOD).get_json()["result"]["what_if"]
    assert what and all({"label", "percent", "change"} <= set(w) for w in what)


def test_risk_levels():
    assert [models.risk_level(p) for p in (0.1, 0.4, 0.8)] == ["Low", "Medium", "High"]


def test_explorer_has_breakdowns_and_metrics():
    data = content.explorer()
    assert len(data["breakdowns"]) >= 6 and data["metrics"]


def test_segment_details_cover_every_segment():
    details = content.segment_details()
    assert len(details) == 5 and all(d["features"] for d in details)
    assert len({d["name"] for d in details}) == 5


def test_default_booking_has_every_form_field():
    for name in list(models.NUMBER_FIELDS) + models.CHOICE_COLUMNS + models.FLAG_FIELDS:
        assert name in DEFAULT_BOOKING
