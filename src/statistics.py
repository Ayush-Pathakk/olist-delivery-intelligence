import numpy as np
import pandas as pd
from scipy import stats

from .config import SEED


def cliffs_delta(a, b) -> float:
    """P(a > b) - P(a < b)."""
    u = stats.mannwhitneyu(a, b, alternative="two-sided").statistic
    return float(2 * u / (len(a) * len(b)) - 1)


def hedges_g(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    n1, n2 = len(a), len(b)
    pooled = np.sqrt(((n1 - 1) * a.var(ddof=1) + (n2 - 1) * b.var(ddof=1)) / (n1 + n2 - 2))
    return float((a.mean() - b.mean()) / pooled * (1 - 3 / (4 * (n1 + n2) - 9))) if pooled > 0 else 0.0


def welch_ci(a, b) -> tuple[float, float, float]:
    """Mean difference a-b with its 95% Welch interval."""
    res = stats.ttest_ind(a, b, equal_var=False)
    ci = res.confidence_interval(0.95)
    return float(np.mean(a) - np.mean(b)), float(ci.low), float(ci.high)


def stratified_difference(df: pd.DataFrame, strata: list[str], n_boot: int = 1000) -> dict:
    """Late minus on-time mean score within strata, weighted by late orders (bootstrap over strata)."""
    g = df.groupby(strata + ["is_late"])["review_score"].mean().unstack()
    weight = df[df.is_late == 1].groupby(strata).size()
    if 0 not in g or 1 not in g:
        return {}
    g = g.dropna()
    if g.empty:
        return {}
    diff, w = (g[1] - g[0]).to_numpy(), weight.reindex(g.index).to_numpy(float)
    rng = np.random.default_rng(SEED)
    boot = []
    for _ in range(n_boot):
        i = rng.integers(0, len(diff), len(diff))
        boot.append(np.average(diff[i], weights=w[i]))
    return {"strata": " x ".join(strata), "difference": float(np.average(diff, weights=w)),
            "ci95": [float(x) for x in np.percentile(boot, [2.5, 97.5])],
            "late_orders_covered": float(w.sum() / weight.sum())}


def _median_days_late(df: pd.DataFrame):
    late = df[df.is_late == 1]
    gap = late.order_delivered_customer_date.dt.normalize() - late.order_estimated_delivery_date.dt.normalize()
    return float(gap.dt.days.median()) if len(late) else None


def compare_reviews(orders: pd.DataFrame) -> dict:
    df = orders.dropna(subset=["review_score"]).copy()
    late = df.loc[df.is_late == 1, "review_score"].to_numpy(float)
    ontime = df.loc[df.is_late == 0, "review_score"].to_numpy(float)
    if min(len(late), len(ontime)) < 10:
        return {"error": "Fewer than 10 reviewed orders in one group; tests not run."}
    mwu = stats.mannwhitneyu(late, ontime, alternative="less")
    welch = stats.ttest_ind(late, ontime, equal_var=False, alternative="less")
    diff, lo, hi = welch_ci(late, ontime)
    p1, p0 = float((late <= 2).mean()), float((ontime <= 2).mean())
    se = np.sqrt(p1 * (1 - p1) / len(late) + p0 * (1 - p0) / len(ontime))
    rng = np.random.default_rng(SEED)
    deltas = [cliffs_delta(rng.choice(late, len(late)), rng.choice(ontime, len(ontime))) for _ in range(500)]
    df["month"] = df.order_purchase_timestamp.dt.strftime("%Y-%m")
    df["freight_band"] = pd.qcut(df.freight_value.rank(method="first"), 4, labels=False)
    # Sensitivity: surveys can be sent before a late parcel arrives.
    after = df[df.review_creation_date >= df.order_delivered_customer_date.dt.normalize()]
    a1 = after.loc[after.is_late == 1, "review_score"]
    a0 = after.loc[after.is_late == 0, "review_score"]
    return {
        "h0": "Review scores of late and on-time orders come from the same distribution.",
        "h1": "Late orders tend to receive lower review scores (one-sided).",
        "n_late": len(late), "n_on_time": len(ontime),
        "mean_late": float(late.mean()), "mean_on_time": float(ontime.mean()),
        "median_late": float(np.median(late)), "median_on_time": float(np.median(ontime)),
        "mann_whitney_u": float(mwu.statistic), "mann_whitney_p": float(mwu.pvalue),
        "welch_t": float(welch.statistic), "welch_p": float(welch.pvalue),
        "mean_difference": diff, "mean_difference_ci95": [lo, hi],
        "cliffs_delta": cliffs_delta(late, ontime),
        "cliffs_delta_ci95": [float(x) for x in np.percentile(deltas, [2.5, 97.5])],
        "hedges_g": hedges_g(late, ontime),
        "negative_share_late": p1, "negative_share_on_time": p0,
        "negative_risk_difference": p1 - p0,
        "negative_risk_difference_ci95": [float(p1 - p0 - 1.96 * se), float(p1 - p0 + 1.96 * se)],
        "negative_risk_ratio": p1 / p0 if p0 else None,
        "assumptions": {
            "skew_late": float(stats.skew(late)), "skew_on_time": float(stats.skew(ontime)),
            "levene_p": float(stats.levene(late, ontime, center="median").pvalue),
            "note": "Scores are ordinal, bounded and non-normal, so Mann-Whitney is primary. Welch allows unequal "
                    "variances. Both assume independent orders; repeat sellers and customers weaken this.",
        },
        "stratified": [s for s in (stratified_difference(df, c) for c in
                       (["category"], ["customer_state"], ["seller_id"], ["freight_band"], ["month"],
                        ["category", "customer_state", "freight_band"])) if s],
        "reviews_created_after_delivery": {
            "n_late": len(a1), "n_on_time": len(a0),
            "median_days_late_after": _median_days_late(after),
            "median_days_late_all": _median_days_late(df),
            "mean_difference": float(a1.mean() - a0.mean()) if len(a1) and len(a0) else None},
    }
