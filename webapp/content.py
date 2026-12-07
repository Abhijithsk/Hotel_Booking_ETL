"""Turns the project's CSV reports into plain data for the templates."""
import pandas as pd

from .paths import DATA_PATH, REPORTS_DIR, SUPERVISED_RESULTS, UNSUPERVISED_RESULTS, CHART_DIRS

PRETTY_MODELS = {
    "linear_regression": "Linear regression", "logistic_regression": "Logistic regression",
    "knn": "K-nearest neighbours", "svm": "Support vector machine",
    "decision_tree": "Decision tree", "random_forest": "Random forest",
    "kmeans": "K-Means", "agglomerative": "Agglomerative", "gmm": "Gaussian mixture",
    "hdbscan": "HDBSCAN",
}
PRETTY_VALUES = {
    "ta/to": "Travel agent / tour operator", "online ta": "Online travel agent",
    "offline ta/to": "Offline travel agent", "gds": "Global distribution system",
    "bb": "Bed and breakfast", "hb": "Half board", "fb": "Full board", "sc": "Self catering",
    "no deposit": "No deposit", "non refund": "Non-refundable", "refundable": "Refundable",
}
EDA_CHARTS = [
    ("01_overview.png", "Overview", "The shape of the dataset in one picture.", "Demand"),
    ("02_monthly_bookings.png", "Bookings by month", "Demand peaks in summer.", "Demand"),
    ("03_price_seasonality.png", "Price through the year", "Prices follow demand.", "Price"),
    ("04_distributions.png", "Distributions", "Lead time and price are skewed.", "Price"),
    ("05_price_by_hotel.png", "Price by hotel", "The resort hotel is cheaper off season.", "Price"),
    ("06_cancel_by_lead_time.png", "Cancellations by lead time",
     "The earlier the booking, the likelier the cancellation.", "Cancellations"),
    ("07_cancel_by_segment_country.png", "Segment and country",
     "Online agents cancel most.", "Cancellations"),
    ("08_cancel_signals.png", "Cancellation signals", "Deposits and requests matter.",
     "Cancellations"),
    ("09_monthly_revenue.png", "Revenue by month", "Revenue follows bookings.", "Demand"),
    ("10_correlation.png", "Correlations", "How the numbers move together.", "Price"),
]
SEGMENT_TEXT = {
    "Families": ("bi-people", "Travel with children. They book more nights and pay more."),
    "Loyal repeat guests": ("bi-star", "Come back often and almost never cancel."),
    "Long-wait bookings": ("bi-hourglass-split", "Spend a long time on a waiting list."),
    "Direct and company bookers": ("bi-building", "Book directly or through a company."),
    "Standard agent bookings": ("bi-briefcase", "The typical booking made through an agent."),
}
MODEL_KEYS = ["linear_regression", "logistic_regression", "knn", "svm", "decision_tree",
              "random_forest"]


def pretty(value):
    value = str(value)
    if value in PRETTY_VALUES:
        return PRETTY_VALUES[value]
    if len(value) <= 3 and value.isalpha() and value.isupper():
        return value
    return value.replace("_", " ").capitalize() if len(value) > 1 else value.upper()


def read_csv(path):
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def records(frame):
    return frame.to_dict(orient="records")


def clean_note(text):
    text = str(text).replace("cat__", "").replace("num__", "").replace("_", " ")
    return text


def chart_exists(area, name):
    folder = CHART_DIRS.get(area)
    return bool(folder and (folder / name).is_file())


def monthly():
    return records(read_csv(REPORTS_DIR / "monthly_report.csv")[
        ["arrival_year_month", "total_bookings", "cancelled_bookings", "cancellation_rate_pct"]])


def transformation_log():
    return records(read_csv(REPORTS_DIR / "transformation_log.csv"))


def eda_charts():
    return [dict(file=f, title=t, text=x, theme=th) for f, t, x, th in EDA_CHARTS]


def _bookings():
    return pd.read_csv(DATA_PATH, usecols=[
        "hotel", "is_cancelled", "lead_time", "avg_daily_rate", "country", "market_segment",
        "deposit_type", "guest_group", "season"])


def top_countries(n=8):
    d = _bookings()
    t = d.groupby("country").agg(bookings=("is_cancelled", "size"),
                                 cancel=("is_cancelled", "mean")).nlargest(n, "bookings")
    return [dict(country=c, bookings=int(r.bookings), cancel=round(r.cancel * 100, 1))
            for c, r in t.iterrows()]


def hotels():
    d = _bookings()
    t = d.groupby("hotel").agg(bookings=("is_cancelled", "size"), cancel=("is_cancelled", "mean"),
                               rate=("avg_daily_rate", "mean"))
    return [dict(hotel=h.capitalize(), bookings=int(r.bookings),
                 cancel=round(r.cancel * 100, 1), rate=round(r.rate, 1)) for h, r in t.iterrows()]


def supervised():
    frame = read_csv(SUPERVISED_RESULTS / "model_comparison.csv")
    rows = []
    for r in records(frame):
        r["label"] = PRETTY_MODELS.get(r["model"], r["model"])
        r["notes"] = clean_note(r.get("notes", ""))
        rows.append({k: (None if isinstance(v, float) and v != v else v) for k, v in r.items()})
    return rows


def unsupervised():
    rows = []
    for r in records(read_csv(UNSUPERVISED_RESULTS / "model_comparison.csv")):
        r["label"] = PRETTY_MODELS.get(r["model"], r["model"])
        rows.append({k: (None if isinstance(v, float) and v != v else v) for k, v in r.items()})
    return rows


def kmeans_profile():
    return read_csv(UNSUPERVISED_RESULTS / "profiles" / "kmeans_profile.csv")


def name_segments(profile):
    """Give every K-Means cluster a plain name using simple rules on its profile."""
    names, left = {}, set(profile["cluster"])

    def take(column, name):
        pool = profile[profile["cluster"].isin(left)]
        if pool.empty:
            return
        c = int(pool.loc[pool[column].idxmax(), "cluster"])
        names[c] = name
        left.discard(c)

    take("share_with_children", "Families")
    take("share_repeat_guest", "Loyal repeat guests")
    take("avg_waiting_days", "Long-wait bookings")
    take("share_with_company", "Direct and company bookers")
    for c in left:
        names[int(c)] = "Standard agent bookings"
    return names


def segment_cards():
    p = kmeans_profile()
    names = name_segments(p)
    cards = []
    for r in records(p.sort_values("bookings", ascending=False)):
        n = names[int(r["cluster"])]
        icon, text = SEGMENT_TEXT[n]
        cards.append(dict(cluster=int(r["cluster"]), name=n, icon=icon, text=text,
                          share=round(r["share_of_bookings"] * 100, 1),
                          cancel=round(r["cancel_rate"] * 100, 1),
                          rate=round(r["avg_daily_rate"]), lead=round(r["lead_time"])))
    return cards


FEATURES = [("lead_time", "Lead time (days)"), ("total_nights", "Nights"),
            ("avg_daily_rate", "Price per night"), ("total_guests", "Guests"),
            ("share_with_children", "With children"), ("special_requests", "Special requests"),
            ("share_repeat_guest", "Repeat guests"), ("share_with_agent", "Via an agent"),
            ("share_with_company", "Via a company"), ("avg_waiting_days", "Waiting days")]


def segment_details():
    p = kmeans_profile()
    names = name_segments(p)
    total = p["bookings"].sum()
    avg = {k: float((p[k] * p["bookings"]).sum() / total) for k, _ in FEATURES}
    out = []
    for r in records(p.sort_values("bookings", ascending=False)):
        feats = []
        for k, label in FEATURES:
            ratio = r[k] / avg[k] if avg[k] else 1.0
            feats.append(dict(key=k, label=label, value=round(r[k], 2),
                              average=round(avg[k], 2), ratio=round(ratio, 2)))
        out.append(dict(cluster=int(r["cluster"]), name=names[int(r["cluster"])],
                        features=feats))
    return out


def overview():
    d = _bookings()
    sup = [r for r in supervised() if r.get("roc_auc")]
    best = max(sup, key=lambda r: r["roc_auc"]) if sup else None
    return dict(rows=len(d), raw=119390, cancel_rate=round(d["is_cancelled"].mean() * 100, 1),
                best_model=best["label"] if best else "", best_auc="%.3f" % best["roc_auc"]
                if best else "", segments=len(kmeans_profile()))


EXPLORER_METRICS = [("bookings", "Bookings"), ("cancel", "Cancellation rate (%)"),
                    ("rate", "Average price per night (€)")]


def _breakdown(d, key, title, order=None):
    t = d.groupby(key, observed=False).agg(
        bookings=("is_cancelled", "size"), cancel=("is_cancelled", "mean"),
        rate=("avg_daily_rate", "mean"))
    t = t.loc[order] if order else t.sort_values("bookings", ascending=False)
    return dict(id=key, title=title, labels=[pretty(i) for i in t.index],
                bookings=[int(x) for x in t["bookings"]],
                cancel=[round(x * 100, 1) for x in t["cancel"]],
                rate=[round(x, 1) for x in t["rate"]])


def explorer():
    d = _bookings()
    d["lead_band"] = pd.cut(d["lead_time"], [-1, 7, 30, 90, 180, 365, 10000],
                            labels=["0-7 days", "8-30", "31-90", "91-180", "181-365", "366+"])
    top = d["country"].value_counts().head(8).index
    d["top_country"] = d["country"].where(d["country"].isin(top), "Other")
    return dict(metrics=EXPLORER_METRICS, breakdowns=[
        _breakdown(d, "lead_band", "Lead time", list(d["lead_band"].cat.categories)),
        _breakdown(d, "deposit_type", "Deposit"),
        _breakdown(d, "market_segment", "Booked through"),
        _breakdown(d, "guest_group", "Guest group"),
        _breakdown(d, "hotel", "Hotel"),
        _breakdown(d, "top_country", "Country"),
        _breakdown(d, "season", "Season", ["spring", "summer", "autumn", "winter"]),
    ])
