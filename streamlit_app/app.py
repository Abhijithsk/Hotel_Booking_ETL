"""Streamlit version: the same results and predictor as the Flask site, in one script.

Run:  streamlit run streamlit_app/app.py
"""
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from webapp import content  # noqa: E402
from webapp.models import DEFAULT_BOOKING, ModelStore  # noqa: E402

st.set_page_config(page_title="Booking Insights", page_icon=":key:", layout="wide")


@st.cache_resource(show_spinner="Preparing the prediction models (first run only)...")
def get_store():
    s = ModelStore()
    s.ensure()
    return s


@st.cache_data
def load():
    return dict(stats=content.overview(), monthly=pd.DataFrame(content.monthly()),
                explorer=content.explorer(), sup=pd.DataFrame(content.supervised()),
                uns=pd.DataFrame(content.unsupervised()), details=content.segment_details(),
                cards=content.segment_cards(), steps=pd.DataFrame(content.transformation_log()))


data, store = load(), get_store()
st.title("Booking Insights")
st.caption("Hotel booking demand, cancellations and guest segments.")
home, explore, models, segs, predict = st.tabs(
    ["Overview", "Explorer", "Models", "Segments", "Predict"])

with home:
    s = data["stats"]
    c = st.columns(4)
    c[0].metric("Clean bookings", f"{s['rows']:,}", f"from {s['raw']:,} raw rows",
                delta_color="off")
    c[1].metric("Cancelled", f"{s['cancel_rate']}%")
    c[2].metric("Best classifier", s["best_model"], f"ROC-AUC {s['best_auc']}", delta_color="off")
    c[3].metric("Guest segments", s["segments"])
    m = data["monthly"].set_index("arrival_year_month")
    metric = st.radio("Show", ["Bookings", "Cancellation rate"], horizontal=True)
    if metric == "Bookings":
        st.line_chart(m[["total_bookings", "cancelled_bookings"]])
    else:
        st.line_chart(m[["cancellation_rate_pct"]])
    st.subheader("Every cleaning step")
    q = st.text_input("Search the steps")
    steps = data["steps"]
    if q:
        steps = steps[steps.apply(lambda r: q.lower() in " ".join(map(str, r)).lower(), axis=1)]
    st.dataframe(steps, use_container_width=True, hide_index=True)

with explore:
    ex = data["explorer"]
    left, right = st.columns(2)
    group = left.selectbox("Group bookings by", [b["title"] for b in ex["breakdowns"]])
    key = right.selectbox("Measure", [k for k, _ in ex["metrics"]], format_func=dict(
        ex["metrics"]).get)
    b = next(x for x in ex["breakdowns"] if x["title"] == group)
    frame = pd.DataFrame({"group": b["labels"], "Bookings": b["bookings"],
                          "Cancelled %": b["cancel"], "Avg price": b["rate"]})
    column = {"bookings": "Bookings", "cancel": "Cancelled %", "rate": "Avg price"}[key]
    st.bar_chart(frame.set_index("group")[column])
    st.dataframe(frame, use_container_width=True, hide_index=True)

with models:
    sup = data["sup"]
    clf = sup[sup["roc_auc"].notna()]
    score = st.radio("Score", ["roc_auc", "accuracy", "f1", "recall", "precision"], horizontal=True)
    st.bar_chart(clf.set_index("label")[score])
    st.dataframe(clf[["label", "accuracy", "precision", "recall", "f1", "roc_auc", "notes"]],
                 use_container_width=True, hide_index=True)
    st.subheader("Clustering models")
    st.dataframe(data["uns"][["label", "n_clusters", "silhouette", "davies_bouldin",
                              "stability_ari", "noise_pct"]],
                 use_container_width=True, hide_index=True)
    shots = [("supervised", "model_comparison.png"), ("supervised", "random_forest_evaluation.png"),
             ("supervised", "random_forest_importance.png")]
    cols = st.columns(len(shots))
    for col, (area, name) in zip(cols, shots):
        if content.chart_exists(area, name):
            from webapp.paths import CHART_DIRS
            col.image(str(CHART_DIRS[area] / name), caption=name.replace("_", " ")[:-4])

with segs:
    names = [d["name"] for d in data["details"]]
    pick = st.radio("Segment", names, horizontal=True)
    card = next(c for c in data["cards"] if c["name"] == pick)
    detail = next(d for d in data["details"] if d["name"] == pick)
    st.write(card["text"])
    k = st.columns(4)
    k[0].metric("Share of bookings", f"{card['share']}%")
    k[1].metric("Cancel rate", f"{card['cancel']}%")
    k[2].metric("Avg price", f"€{card['rate']}")
    k[3].metric("Lead time", f"{card['lead']} days")
    ratio = pd.DataFrame({"feature": [f["label"] for f in detail["features"]],
                          "Times the average": [f["ratio"] for f in detail["features"]]})
    st.bar_chart(ratio.set_index("feature"))
    st.dataframe(pd.DataFrame(detail["features"])[["label", "value", "average"]],
                 use_container_width=True, hide_index=True)

with predict:
    ch = store.meta()["choices"]
    d = DEFAULT_BOOKING
    a, b2, c2 = st.columns(3)
    hotel = a.selectbox("Hotel", ch["hotel"], index=ch["hotel"].index(d["hotel"]))
    arrival = b2.date_input("Arrival date", date(2017, 8, 15))
    lead = c2.slider("Lead time (days)", 0, 400, d["lead_time"])
    a, b2, c2 = st.columns(3)
    adults = a.number_input("Adults", 1, 10, d["adults"])
    children = b2.number_input("Children", 0, 10, d["children"])
    babies = c2.number_input("Babies", 0, 5, d["babies"])
    a, b2, c2 = st.columns(3)
    market = a.selectbox("Booked through", ch["market_segment"],
                         index=ch["market_segment"].index(d["market_segment"]),
                         format_func=content.pretty)
    channel = b2.selectbox("Distribution channel", ch["distribution_channel"],
                           index=ch["distribution_channel"].index(d["distribution_channel"]),
                           format_func=content.pretty)
    deposit = c2.selectbox("Deposit", ch["deposit_type"],
                           index=ch["deposit_type"].index(d["deposit_type"]),
                           format_func=content.pretty)
    a, b2, c2 = st.columns(3)
    rate = a.slider("Price per night (€)", 0, 400, int(d["avg_daily_rate"]))
    requests = b2.number_input("Special requests", 0, 5, d["special_requests"])
    earlier = c2.number_input("Earlier cancellations", 0, 30, 0)
    a, b2, c2 = st.columns(3)
    repeat = a.toggle("Returning guest")
    agent = b2.toggle("Booked through an agent", value=True)
    company = c2.toggle("Booked by a company")

    raw = dict(d, hotel=hotel, arrival_date=arrival.isoformat(), lead_time=lead, adults=adults,
               children=children, babies=babies, market_segment=market,
               distribution_channel=channel, deposit_type=deposit, avg_daily_rate=rate,
               special_requests=requests, previous_cancellations=earlier,
               is_repeat_guest=int(repeat), has_agent=int(agent), has_company=int(company))
    values, errors = store.parse(raw)
    if errors:
        st.error("; ".join(f"{k}: {v}" for k, v in errors.items()))
    else:
        r = store.predict(values)
        st.divider()
        x, y = st.columns([1, 2])
        x.metric("Cancellation risk", f"{r['percent']}%",
                 f"{r['percent'] - r['baseline_percent']:+.1f} vs average", delta_color="inverse")
        x.progress(min(int(r["percent"]), 100))
        verdict = {"Low": "Likely to show up", "Medium": "Could go either way",
                   "High": "Likely to cancel"}[r["risk"]]
        (st.success if r["risk"] == "Low" else st.warning if r["risk"] == "Medium"
         else st.error)(f"{verdict} ({r['risk']} risk)")
        y.write(f"**Guest segment: {r['segment']['name']}**. {r['segment']['text']}")
        y.caption(f"{r['segment']['share']}% of bookings, {r['segment']['cancel_rate']}% cancel")
        if r["what_if"]:
            y.write("**What would change it**")
            y.dataframe(pd.DataFrame(r["what_if"]).rename(columns={
                "label": "Change", "percent": "New risk %", "change": "Difference"}),
                hide_index=True, use_container_width=True)
