"""Streamlit dashboard. Reads saved results only; never trains."""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(os.environ.get("OLIST_OUTPUT_DIR", Path(__file__).parent))
ART, FIG = ROOT / "artifacts", ROOT / "reports" / "figures"

st.set_page_config(page_title="Olist Delivery Delays", layout="wide")
st.title("E-commerce Delivery Delays and Review Scores")

if not (ART / "results.json").exists():
    st.warning("No results yet. Put the CSV files in data/raw/ and run python run_pipeline.py, then reload this page.")
    st.stop()
try:
    R = json.loads((ART / "results.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    st.error("results.json cannot be read. Run python run_pipeline.py again.")
    st.stop()
if R["synthetic"]:
    st.error("SYNTHETIC DEMO DATA. These are not business findings.")


def figure(name):
    path = FIG / f"{name}.png"
    if path.exists():
        st.image(str(path))
    else:
        st.warning(f"Chart {name} is missing. Run python run_pipeline.py again.")


def table(name, **query):
    path = ART / f"{name}.csv"
    if not path.exists():
        st.warning(f"Table {name} is missing. Run python run_pipeline.py again.")
        return
    st.dataframe(pd.read_csv(path), hide_index=True, **query)


k, s, m = R["kpis"], R["statistics"], R["model"]
page = st.sidebar.radio("Page", ["Overview", "Delivery delays", "Customer reviews", "Statistics",
                                 "Model", "Seller and regional risk"])

if page == "Overview":
    a, b, c, d = st.columns(4)
    a.metric("Delivered orders", f"{k['delivered_orders']:,}")
    b.metric("Late rate", f"{k['late_rate']:.1%}")
    c.metric("Median delivery days", f"{k['median_delivery_days']:.1f}")
    d.metric("Average review", f"{k['average_review']:.2f}")
    st.metric("Order value on late orders (BRL, not lost revenue)", f"{k['late_order_value']:,.0f}")
    memo = ROOT / "reports" / "business_memo.md"
    if memo.exists():
        st.markdown(memo.read_text(encoding="utf-8"))
elif page == "Delivery delays":
    for name in ("delivery_days", "monthly_late_rate", "regional_late_rate", "freight"):
        figure(name)
elif page == "Customer reviews":
    figure("review_scores")
    table("review_distribution")
elif page == "Statistics":
    if "error" in s:
        st.warning(s["error"])
    else:
        a, b, c = st.columns(3)
        a.metric("Mean score difference", f"{s['mean_difference']:.2f}")
        b.metric("Cliff's delta", f"{s['cliffs_delta']:.2f}")
        c.metric("Extra share of 1-2 stars", f"{s['negative_risk_difference']:.1%}")
        st.write("Differences are late minus on time. Association, not causation.")
        st.subheader("Within-group comparisons")
        st.dataframe(pd.DataFrame(s["stratified"]).astype(str), hide_index=True)
        st.subheader("Full results")
        st.json(s)
elif page == "Model":
    st.write(f"Selected on validation PR-AUC: **{m['selected']}**")
    rows = {**{f"validation: {n}": v for n, v in m["validation"].items()},
            f"TEST: {m['selected']}": m["test"], "TEST: dummy": m["test_dummy"]}
    st.dataframe(pd.DataFrame(rows).T.drop(columns="confusion_matrix").astype(float).round(3))
    figure("precision_recall")
    figure("confusion_matrix")
    st.subheader("Permutation importance (validation)")
    table("feature_importance")
    st.subheader("Test errors by customer state")
    table("error_analysis")
else:
    st.write("high_risk: the 95% lower bound of the late rate is above the overall rate.")
    for name in ("sellers", "regions", "categories"):
        st.subheader(name.title())
        table(f"risk_{name}")
