"""Public, read-only Olist dashboard using the saved historical pipeline aggregates."""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).parent / "demo_data"
INDIGO, RUST, TURMERIC, TEAL = "#223B57", "#B83F24", "#E9A72E", "#0F766E"

st.set_page_config(page_title="Olist | Delivery Intelligence", page_icon="📦", layout="wide")
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] {background: #FFF8ED;}
    [data-testid="stSidebar"] {background: #EEE4CB;}
    .block-container {padding-top: 2rem; padding-bottom: 2rem; max-width: 1180px;}
    h1, h2, h3 {color: #223B57;}
    .hero {background: #223B57; color: #FFF8ED; border-left: 8px solid #E9A72E;
           padding: 1.6rem 1.9rem; border-radius: 12px; margin-bottom: 1rem;}
    .hero h1 {font-family: Georgia, serif; color: #FFF8ED; font-size: clamp(1.7rem, 4vw, 2.6rem);
              margin: .2rem 0 .4rem; line-height: 1.12;}
    .hero p {color: #EEE4CB; max-width: 780px; margin: 0;}
    .kicker {font-size: .72rem; font-weight: 700; letter-spacing: .15em; color: #E9A72E;}
    [data-testid="stMetric"] {background: #fffdf7; border: 1px solid #E2D2B5;
        border-top: 4px solid #B83F24; padding: .85rem 1rem; border-radius: 8px;}
    [data-testid="stMetricValue"] {color: #223B57; font-weight: 700;}
    .note {border-left: 4px solid #B83F24; background: #F5E8D1; padding: .8rem 1rem;
           color: #223B57; border-radius: 6px;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load():
    return json.loads((DATA / "results.json").read_text(encoding="utf-8"))


@st.cache_data
def table(name):
    return pd.read_csv(DATA / f"{name}.csv")


def pct(x):
    return f"{x:.1%}"


def chart(c):
    st.altair_chart(c.configure_view(strokeOpacity=0).configure_axis(
        labelColor=INDIGO, titleColor=INDIGO, gridColor="#E8DCC4"
    ).configure_legend(labelColor=INDIGO, titleColor=INDIGO), use_container_width=True)


try:
    r = load()
except (OSError, ValueError):
    st.error("The historical snapshot is unavailable. See the repository for the analysis pipeline.")
    st.stop()

k, s, m = r["kpis"], r["statistics"], r["model"]
st.sidebar.markdown("### Olist / Insight Studio")
st.sidebar.caption("BRAZILIAN E-COMMERCE • HISTORICAL STUDY")
page = st.sidebar.radio("Explore", [
    "Overview", "Risk explorer", "Review evidence", "Model audit", "How it works"
])
st.sidebar.markdown("---")
st.sidebar.caption("Read-only public aggregates. No sign-in, no API calls or customer data.")
st.sidebar.markdown("[View source code](https://github.com/Ayush-Pathakk/olist-delivery-intelligence)")

st.markdown("""
<div class="hero">
  <div class="kicker">DELIVERY INTELLIGENCE / 01 — HISTORICAL ANALYTICS</div>
  <h1>From delivery data to better decisions.</h1>
  <p>Explore actual Olist delivery patterns, review outcomes and model reliability.
  SQL-backed analysis of Brazilian orders, 2016–2018.</p>
</div>
""", unsafe_allow_html=True)
st.caption("MEASURED PIPELINE RESULTS  •  96,470 delivered orders  •  Public aggregate-only snapshot")

if page == "Overview":
    a, b, c, d = st.columns(4)
    a.metric("Delivered orders", f"{k['delivered_orders']:,}")
    b.metric("Late deliveries", pct(k["late_rate"]), f"{k['late_orders']:,} orders", delta_color="off")
    c.metric("Median delivery", f"{k['median_delivery_days']:.1f} days")
    d.metric("Mean review", f"{k['average_review']:.2f} / 5")
    st.subheader("Delivery performance by month")
    df = table("monthly_late_rate")
    months = df.month.tolist()
    start, end = st.select_slider("Purchase month range", options=months, value=(months[0], months[-1]))
    selected = df[df.month.between(start, end)]
    a, b = st.columns(2)
    a.metric("Orders in selected months", f"{selected.orders.sum():,}")
    b.metric("Weighted late rate", pct(selected.late_orders.sum() / selected.orders.sum()))
    line = alt.Chart(selected).mark_line(point=True, color=RUST, strokeWidth=3).encode(
        x=alt.X("month:O", title="Purchase month"), y=alt.Y("late_rate:Q", title="Late rate", axis=alt.Axis(format="%")),
        tooltip=[alt.Tooltip("month:O"), alt.Tooltip("orders:Q", format=","), alt.Tooltip("late_orders:Q", format=","),
                 alt.Tooltip("late_rate:Q", format=".2%")])
    baseline = alt.Chart(pd.DataFrame({"rate": [k["late_rate"]]})).mark_rule(color=INDIGO, strokeDash=[5, 4]).encode(y="rate:Q")
    chart((line + baseline).properties(height=300))
    st.caption("The dashed line is the complete-cohort late rate. Months with fewer than 100 orders are suppressed, so totals in this chart may be below the headline.")
    a, b = st.columns(2)
    a.subheader("The customer experience")
    a.metric("Mean review gap: late minus on-time", f"{s['mean_difference']:.2f} stars")
    a.write("The observed gap shrinks when considering only reviews created on or after delivery. It is an association, not a causal estimate.")
    b.subheader("The business exposure")
    b.metric("Order value on late shipments", f"BRL {k['late_order_value']:,.0f}")
    b.write("This is the recorded value of delayed orders, not lost revenue or proven savings.")
elif page == "Risk explorer":
    st.subheader("Where should operations investigate first?")
    group = st.radio("Group by", ["Customer state", "Product category", "Seller state"], horizontal=True)
    if group == "Seller state":
        df = table("seller_state_risk")
        st.caption("Aggregated across sellers with at least 30 orders; only states with 10 or more eligible sellers are shown. No seller IDs are exposed.")
        states = st.multiselect("Seller states", df.seller_state.tolist(), default=df.seller_state.tolist())
        shown = df[df.seller_state.isin(states)]
        a, b = st.columns(2)
        a.metric("Eligible sellers (selected states)", f"{shown.eligible_sellers.sum():,}")
        b.metric("Flagged sellers", f"{shown.high_risk_sellers.sum():,}")
        chart(alt.Chart(shown).mark_bar(color=RUST).encode(
            x=alt.X("high_risk_sellers:Q", title="Flagged sellers"),
            y=alt.Y("seller_state:N", sort="-x", title="Seller state"),
            tooltip=["seller_state", "eligible_sellers", "high_risk_sellers"]
        ).properties(height=320))
        st.dataframe(shown, hide_index=True, use_container_width=True)
    else:
        is_region = group == "Customer state"
        label = "customer_state" if is_region else "category"
        df = table("risk_regions" if is_region else "risk_categories")
        left, right = st.columns(2)
        minimum = left.selectbox("Minimum group size", [100, 250, 500, 1000])
        flagged_only = right.toggle("Only statistically flagged groups", value=False)
        candidates = df[df.orders >= minimum]
        if flagged_only:
            candidates = candidates[candidates.high_risk]
        chosen = st.multiselect("Limit to groups (optional)", sorted(candidates[label].tolist()))
        if chosen:
            candidates = candidates[candidates[label].isin(chosen)]
        rank = st.radio("Rank by", ["Late rate", "Late orders"], horizontal=True)
        score = "late_rate" if rank == "Late rate" else "late_orders"
        top = candidates.sort_values(score, ascending=False).head(12).copy()
        if candidates.empty:
            st.info("No matching groups. Lower the minimum or reset the filters.")
        else:
            a, b, c = st.columns(3)
            a.metric("Groups matching", len(candidates))
            b.metric("Orders in matching groups", f"{candidates.orders.sum():,}")
            c.metric("Weight-adjusted late rate", pct(candidates.late_orders.sum() / candidates.orders.sum()))
            top["flag"] = top.high_risk.map({True: "Flagged", False: "Not flagged"})
            chart(alt.Chart(top).mark_bar(cornerRadiusEnd=4).encode(
                y=alt.Y(f"{label}:N", sort="-x", title=None),
                x=alt.X(f"{score}:Q", title=rank, axis=alt.Axis(format="%" if score == "late_rate" else ",")),
                color=alt.Color("flag:N", scale=alt.Scale(domain=["Flagged", "Not flagged"], range=[RUST, TEAL]), title=None),
                tooltip=[label, "orders", "late_orders", alt.Tooltip("late_rate:Q", format=".1%"),
                         alt.Tooltip("late_rate_lower95:Q", title="95% lower bound", format=".1%")]
            ).properties(height=max(240, 27 * len(top))))
            view = candidates[[label, "orders", "late_orders", "late_rate", "late_rate_lower95", "avg_review", "high_risk"]]
            st.dataframe(view.sort_values(score, ascending=False), hide_index=True, use_container_width=True,
                column_config={"late_rate": st.column_config.NumberColumn("Late rate", format="percent"),
                               "late_rate_lower95": st.column_config.NumberColumn("95% lower bound", format="percent"),
                               "avg_review": st.column_config.NumberColumn("Avg review", format="%.2f")})
    st.markdown('<div class="note"><strong>Flag rule:</strong> the 95% Wilson lower bound for a group’s late rate must exceed the overall late rate. Use the flags to prioritise investigation rather than assign blame.</div>', unsafe_allow_html=True)
elif page == "Review evidence":
    st.subheader("Do late deliveries receive worse reviews?")
    a, b, c = st.columns(3)
    a.metric("Late orders: mean review", f"{s['mean_late']:.2f} / 5")
    b.metric("On-time: mean review", f"{s['mean_on_time']:.2f} / 5")
    c.metric("Share of 1–2 stars gap", f"{s['negative_risk_difference'] * 100:.1f} pp")
    df = table("review_distribution")
    df["Delivery"] = df.is_late.map({0: "On time", 1: "Late"})
    st.markdown("**Review distribution**")
    modes = st.radio("Display", ["Share within delivery group", "Order count"], horizontal=True)
    field = "share" if modes.startswith("Share") else "orders"
    chart(alt.Chart(df).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("review_score:O", title="Review stars"),
        xOffset="Delivery:N", y=alt.Y(f"{field}:Q", title=modes, axis=alt.Axis(format="%" if field == "share" else ",")),
        color=alt.Color("Delivery:N", scale=alt.Scale(domain=["On time", "Late"], range=[TEAL, RUST])),
        tooltip=["Delivery:N", "review_score:O", "orders:Q", alt.Tooltip("share:Q", format=".1%")]
    ).properties(height=300))
    st.markdown("**Sensitivity check**")
    source = st.radio("Review timing", ["All rated deliveries", "Reviews created on/after delivery"], horizontal=True)
    after = s["reviews_created_after_delivery"]
    if source == "All rated deliveries":
        lower, upper = s["mean_difference_ci95"]
        a, b, c = st.columns(3)
        a.metric("Mean difference", f"{s['mean_difference']:.2f} stars")
        b.metric("95% interval", f"{lower:.2f} to {upper:.2f}")
        c.metric("Cliff’s delta", f"{s['cliffs_delta']:.2f}")
        st.write(f"One-sided Mann–Whitney U test: p < 1e−300; {s['n_late']:,} late and {s['n_on_time']:,} on-time rated orders.")
    else:
        a, b, c = st.columns(3)
        a.metric("Mean difference", f"{after['mean_difference']:.2f} stars")
        b.metric("Late reviews in subset", f"{after['n_late']:,}")
        c.metric("Median days late", f"{after['median_days_late_after']:.0f}")
        st.write("The gap changes substantially. This subset excludes reviews created before the parcel arrived and is also selective.")
    st.warning("Observational evidence, not causal proof. Reviews are ordinal, voluntary and can precede delivery; region, seller and category may confound the association.")
    with st.expander("Within-group comparisons (recorded results)"):
        st.dataframe(pd.DataFrame(s["stratified"]).rename(columns={"strata": "Grouping", "difference": "Mean gap",
            "ci95": "95% interval", "late_orders_covered": "Late-order coverage"}).astype({"95% interval": str}), hide_index=True)
elif page == "Model audit":
    st.subheader("Model performance and decision limits")
    t, dummy = m["test"], m["test_dummy"]
    a, b, c = st.columns(3)
    a.metric("Test PR-AUC", f"{t['pr_auc']:.4f}", f"baseline {dummy['pr_auc']:.4f}", delta_color="off")
    b.metric("Test precision", pct(t["precision"]))
    c.metric("Test recall", pct(t["recall"]))
    st.warning("Not ready for automated decisions. Most flagged orders arrived on time. Reported precision and recall use the validation-selected threshold; there is no live scoring in this dashboard.")
    mode = st.radio("Evaluation set", ["Held-out test", "Validation comparison"], horizontal=True)
    models = {m["selected"]: t, "dummy": dummy} if mode == "Held-out test" else m["validation"]
    metric = st.radio("Compare metric", ["pr_auc", "precision", "recall", "roc_auc"], horizontal=True,
                      format_func=lambda x: x.replace("_", "-").upper())
    df = pd.DataFrame([{"Model": name.replace("_", " ").title(), "Score": info[metric]} for name, info in models.items()])
    chart(alt.Chart(df).mark_bar(cornerRadiusEnd=5).encode(
        x=alt.X("Score:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format=".0%")),
        y=alt.Y("Model:N", sort="-x", title=None), color=alt.Color("Model:N", legend=None, scale=alt.Scale(range=[TURMERIC, RUST, TEAL])),
        tooltip=["Model", alt.Tooltip("Score:Q", format=".4f")]
    ).properties(height=190))
    tn, fp = t["confusion_matrix"][0]
    fn, tp = t["confusion_matrix"][1]
    st.markdown("**Held-out confusion matrix**")
    st.dataframe(pd.DataFrame([[tn, fp], [fn, tp]], index=["Actual on time", "Actual late"],
                              columns=["Not flagged", "Flagged"]), use_container_width=True)
    st.caption(f"{fp:,} false alarms; {tp:,} correctly flagged late orders. {fn:,} late orders missed.")
    importance = table("feature_importance").head(10)
    st.markdown("**Feature importance (validation)**")
    chart(alt.Chart(importance).mark_bar(color=INDIGO).encode(
        x=alt.X("importance:Q", title="Permutation importance"), y=alt.Y("feature:N", sort="-x", title=None),
        tooltip=["feature", alt.Tooltip("importance:Q", format=".4f"), alt.Tooltip("std:Q", format=".4f")]
    ).properties(height=300))
    st.caption("Predictors available at purchase time only. Test-period prevalence differs from validation.")
    with st.expander("Error counts by customer state (test)"):
        st.dataframe(table("error_analysis"), hide_index=True, use_container_width=True)
else:
    st.subheader("Under the hood")
    st.markdown("**1. SQL** — load nine source tables, aggregate to order grain, join customers/sellers/products/reviews and avoid duplicate order counts. Only delivered orders with valid dates enter this analysis.")
    st.markdown("**2. Statistics** — compare ordinal review outcomes using Mann–Whitney U, confidence intervals, effect size, stratification and delivery-timing sensitivity.")
    st.markdown("**3. ML evaluation** — models use purchase-time features, chronological splits, and only outcomes known at each cutoff. Selection is by validation PR-AUC, not test.")
    split = m["split"]
    st.dataframe(pd.DataFrame([{"Split": name, **split[name]} for name in ("train", "validation", "test")]), hide_index=True, use_container_width=True)
    st.markdown("**4. Proposed decisions** — check estimates and carrier performance in high-risk regions; audit handling times; experiment with proactive updates. These are suggestions to evaluate, not demonstrated causal fixes.")
    st.markdown("**SQL evidence**")
    sql_files = {"Order-grain join": "00_order_base.sql", "Monthly late rate": "monthly_late_rate.sql",
                 "Regional performance": "regional_performance.sql", "Review distribution": "review_distribution.sql"}
    query = st.selectbox("Inspect an actual project query", list(sql_files))
    st.code((Path(__file__).parent / "sql" / sql_files[query]).read_text(encoding="utf-8"), language="sql")
    st.markdown("**Data and limits**")
    st.write(f"Recorded data: {r['exclusions']['all_orders']:,} original orders; {k['delivered_orders']:,} included delivered orders. Aggregated result files only — no order records, model weights or databases are published by this demo.")
    st.caption("Original data: Brazilian E-Commerce Public Dataset by Olist, CC BY-NC-SA 4.0. Historical educational demonstration; not a production operational tool.")

st.markdown("---")
st.caption("Ayush Pathak • Olist Delivery Intelligence • Source: Brazilian E-Commerce Public Dataset by Olist (CC BY-NC-SA 4.0) • [Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) • [Pipeline code](https://github.com/Ayush-Pathakk/olist-delivery-intelligence)")
