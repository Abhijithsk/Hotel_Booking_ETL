"""The website's pages and the prediction API."""
from flask import (Blueprint, abort, current_app, jsonify, render_template, request,
                   send_from_directory)

from . import content
from .models import DEFAULT_BOOKING, ModelsNotReady
from .paths import CHART_DIRS

bp = Blueprint("main", __name__)

NAV = [("main.home", "Home"), ("main.explore", "Explorer"), ("main.data", "Data"),
       ("main.eda", "Charts"), ("main.supervised", "Models"), ("main.unsupervised", "Segments"),
       ("main.predict", "Predict"), ("main.team", "Team")]
REPO = "https://github.com/Abhijithsk/Hotel_Booking_ETL"
TEAM = [
    ("Abhijith", "Team lead (Member 1)", "@Abhijithsk",
     "Structural cleaning, linear regression, K-Means, pipeline, CI, results and this website."),
    ("Farhan", "Member 2", "@farhanthaha223-hub",
     "Missing values, logistic regression, agglomerative clustering."),
    ("Keerthi", "Member 3", "@KeerthiM-LAL",
     "Invalid values and outliers, KNN and SVM, Gaussian mixture."),
    ("Anaz", "Member 4", "@anazzmuhmad",
     "Features and reports, decision tree and random forest, HDBSCAN."),
]


def store():
    return current_app.extensions["models"]


@bp.app_context_processor
def inject():
    return dict(nav=NAV, repo_url=REPO)


@bp.get("/")
def home():
    s = store()
    return render_template("home.html", stats=content.overview(), monthly=content.monthly(),
                           segments=content.segment_cards(), meta=s.meta(), ready=s.ready(),
                           defaults=DEFAULT_BOOKING)


@bp.get("/explore")
def explore():
    return render_template("explore.html", data=content.explorer())


@bp.get("/data")
def data():
    return render_template("data.html", steps=content.transformation_log(),
                           stats=content.overview(), countries=content.top_countries(),
                           hotels=content.hotels())


@bp.get("/eda")
def eda():
    return render_template("eda.html", charts=content.eda_charts())


@bp.get("/supervised")
def supervised():
    rows = content.supervised()
    return render_template("supervised.html", rows=rows,
                           clf=[r for r in rows if r.get("roc_auc")],
                           reg=[r for r in rows if r.get("r2")])


@bp.get("/unsupervised")
def unsupervised():
    return render_template("unsupervised.html", uns=content.unsupervised(),
                           details=content.segment_details(),
                           has_chart=content.chart_exists)


@bp.get("/predict")
def predict():
    s = store()
    return render_template("predict.html", meta=s.meta(), ready=s.ready(),
                           defaults=DEFAULT_BOOKING)


@bp.post("/api/predict")
def api_predict():
    s = store()
    if not s.ready():
        return jsonify(ok=False, message="The models are not built yet."), 503
    raw = request.get_json(silent=True) or request.form
    values, errors = s.parse(raw)
    if errors:
        return jsonify(ok=False, errors=errors), 400
    try:
        return jsonify(ok=True, result=s.predict(values))
    except ModelsNotReady:
        return jsonify(ok=False, message="The models are not built yet."), 503


@bp.get("/team")
def team():
    return render_template("team.html", team=TEAM)


@bp.get("/charts/<area>/<path:name>")
def chart(area, name):
    folder = CHART_DIRS.get(area)
    if folder is None or not name.endswith(".png"):
        abort(404)
    return send_from_directory(folder, name)


@bp.get("/healthz")
def healthz():
    return jsonify(status="ok", models_ready=store().ready())


@bp.app_errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, title="Page not found",
                           text="That page does not exist. Use the menu to find your way."), 404


@bp.app_errorhandler(500)
def server_error(_):
    return render_template("error.html", code=500, title="Something went wrong",
                           text="The server hit a problem. Try again in a moment."), 500
