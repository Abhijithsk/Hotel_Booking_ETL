"""Prediction service: a Random Forest for cancellation risk and K-Means for the guest segment."""
import json
from datetime import date

import joblib
import pandas as pd
import sklearn
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from supervised_model import common as sup
from unsupervised_model import common as uns

from . import content
from .paths import DATA_PATH, MODELS_DIR

DEFAULT_BOOKING = dict(
    hotel="city hotel", lead_time=45, weekend_nights=1, week_nights=2, adults=2, children=0,
    babies=0, country="PRT", customer_type="transient", is_repeat_guest=0,
    market_segment="online ta", distribution_channel="ta/to", deposit_type="no deposit",
    meal="bb", reserved_room_type="a", avg_daily_rate=100, special_requests=1,
    booking_changes=0, waiting_days=0, has_agent=1, has_company=0, previous_cancellations=0,
    previous_bookings_kept=0)

NUMBER_FIELDS = dict(
    lead_time=(0, 700), weekend_nights=(0, 20), week_nights=(0, 40), adults=(0, 10),
    children=(0, 10), babies=(0, 5), avg_daily_rate=(0, 1000), special_requests=(0, 5),
    booking_changes=(0, 20), waiting_days=(0, 400), previous_cancellations=(0, 30),
    previous_bookings_kept=(0, 80))
CHOICE_COLUMNS = ["hotel", "country", "customer_type", "market_segment", "distribution_channel",
                  "deposit_type", "meal", "reserved_room_type"]
FLAG_FIELDS = ["is_repeat_guest", "has_agent", "has_company"]

WHAT_IFS = [
    ("Book only 14 days ahead", dict(lead_time=14)),
    ("Two special requests", dict(special_requests=2)),
    ("Ask for a deposit that cannot be refunded", dict(deposit_type="non refund")),
    ("No earlier cancellations", dict(previous_cancellations=0)),
]


class ModelsNotReady(RuntimeError):
    pass


def risk_level(p):
    return "Low" if p < 0.30 else "Medium" if p < 0.55 else "High"


def build(directory=MODELS_DIR, data_path=DATA_PATH):
    directory.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(data_path)
    numeric, categorical = sup.feature_lists("classification")
    clf = Pipeline([
        ("prep", sup.build_preprocessor("classification", scale=False)),
        ("model", RandomForestClassifier(n_estimators=200, max_depth=20, min_samples_leaf=3,
                                         max_features="sqrt", n_jobs=-1, random_state=sup.SEED))])
    clf.fit(df[numeric + categorical], df["is_cancelled"])

    unlabelled = df.drop(columns=[c for c in uns.LABEL_COLUMNS if c in df.columns])
    feats = uns.build_features(unlabelled)
    scaler = StandardScaler().fit(feats)
    km = KMeans(n_clusters=5, n_init=10, random_state=uns.SEED).fit(scaler.transform(feats))
    labels = km.labels_
    work = df.assign(cluster=labels)
    segs = {}
    prof = work.groupby("cluster").agg(
        share=("is_cancelled", "size"), cancel=("is_cancelled", "mean"),
        rate=("avg_daily_rate", "mean"), lead=("lead_time", "mean"),
        kids=("children", "mean"), rep=("is_repeat_guest", "mean"),
        comp=("has_company", "mean"), wait=("waiting_days", "mean"))
    own = {}
    left = set(prof.index)
    for col, name in [("kids", "Families"), ("rep", "Loyal repeat guests"),
                      ("wait", "Long-wait bookings"), ("comp", "Direct and company bookers")]:
        c = prof.loc[list(left), col].idxmax()
        own[int(c)] = name
        left.discard(c)
    for c in left:
        own[int(c)] = "Standard agent bookings"
    for c, r in prof.iterrows():
        name = own[int(c)]
        icon, text = content.SEGMENT_TEXT[name]
        segs[str(int(c))] = dict(
            name=name, icon=icon, text=text, share=round(r.share / len(df) * 100, 1),
            cancel_rate=round(r.cancel * 100, 1), avg_daily_rate=round(r.rate, 1),
            lead_time=round(r.lead, 1))
    joblib.dump(clf, directory / "classifier.joblib", compress=3)
    joblib.dump(dict(scaler=scaler, kmeans=km), directory / "segments.joblib", compress=3)
    choices = {c: sorted(df[c].dropna().unique().tolist()) for c in CHOICE_COLUMNS}
    meta = dict(sklearn=sklearn.__version__, rows=int(len(df)),
                baseline=round(float(df["is_cancelled"].mean()) * 100, 1),
                segments=segs, choices=choices)
    (directory / "meta.json").write_text(json.dumps(meta))
    return meta


class ModelStore:
    def __init__(self, directory=MODELS_DIR):
        self.dir = directory
        self._clf = self._seg = self._meta = None

    def meta(self):
        if self._meta is None:
            f = self.dir / "meta.json"
            if f.exists():
                self._meta = json.loads(f.read_text())
        return self._meta

    def ready(self):
        m = self.meta()
        return bool(m and m.get("sklearn") == sklearn.__version__
                    and (self.dir / "classifier.joblib").exists()
                    and (self.dir / "segments.joblib").exists())

    def ensure(self, force=False):
        if force or not self.ready():
            self._meta = build(self.dir)
        self._load()

    def _load(self):
        if self._clf is None:
            if not self.ready():
                raise ModelsNotReady()
            self._clf = joblib.load(self.dir / "classifier.joblib")
            self._seg = joblib.load(self.dir / "segments.joblib")

    def parse(self, raw):
        """Validate a form or JSON payload. Returns (values, errors)."""
        meta, values, errors = self.meta(), {}, {}
        try:
            arrival = date.fromisoformat(str(raw.get("arrival_date", "")))
            values["arrival_date"] = arrival
        except ValueError:
            errors["arrival_date"] = "Enter a date, for example 2017-08-15."
        for name, (low, high) in NUMBER_FIELDS.items():
            try:
                v = float(raw.get(name, ""))
                if not low <= v <= high:
                    raise ValueError
                values[name] = v
            except (TypeError, ValueError):
                errors[name] = "Enter a number from %s to %s." % (low, high)
        for name in CHOICE_COLUMNS:
            v = str(raw.get(name, "")).strip()
            if meta and v not in meta["choices"][name]:
                errors[name] = "Choose one of the listed options."
            values[name] = v
        for name in FLAG_FIELDS:
            values[name] = 1 if str(raw.get(name, "0")).lower() in ("1", "true", "on", "yes") else 0
        if "adults" in values and "children" in values and values["adults"] + values["children"] \
                + values.get("babies", 0) < 1:
            errors["adults"] = "At least one guest is needed."
        return values, errors

    def to_row(self, v):
        a = v["arrival_date"]
        season = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
                  6: "summer", 7: "summer", 8: "summer"}.get(a.month, "autumn")
        kids = v["children"] + v["babies"]
        group = "family" if kids > 0 else "group" if v["adults"] >= 3 else \
            "couple" if v["adults"] == 2 else "solo"
        row = dict(v)
        row.update(season=season, arrival_year=a.year, arrival_month=a.month,
                   arrival_week=int(a.isocalendar()[1]), arrival_day=a.day,
                   total_guests=v["adults"] + kids,
                   total_nights=v["weekend_nights"] + v["week_nights"], guest_group=group)
        return row

    def predict(self, v):
        self._load()
        numeric, categorical = sup.feature_lists("classification")
        base = self.to_row(v)
        rows = [base]
        for _, change in WHAT_IFS:
            alt = dict(v)
            alt.update(change)
            rows.append(self.to_row(alt))
        frame = pd.DataFrame(rows)[numeric + categorical]
        p = self._clf.predict_proba(frame)[:, 1]
        p0 = float(p[0])
        meta = self.meta()
        feats = uns.build_features(pd.DataFrame([base]))
        cluster = int(self._seg["kmeans"].predict(self._seg["scaler"].transform(feats))[0])
        what = [dict(label=label, percent=round(float(x) * 100, 1),
                     change=round((float(x) - p0) * 100, 1))
                for (label, _), x in zip(WHAT_IFS, p[1:])]
        what = [w for w in what if abs(w["change"]) >= 0.1]
        return dict(probability=round(p0, 4), percent=round(p0 * 100, 1), risk=risk_level(p0),
                    baseline_percent=meta["baseline"], segment=meta["segments"][str(cluster)],
                    what_if=what)
