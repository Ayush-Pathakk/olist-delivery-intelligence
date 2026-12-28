import numpy as np
import pandas as pd

from .config import MIN_SELLER_ORDERS


def wilson_lower(successes, n, z: float = 1.96):
    p = successes / n
    return (p + z**2 / (2 * n) - z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))) / (1 + z**2 / n)


def risk_tables(sql: dict, overall: float) -> dict:
    """A group is high risk when the 95% lower bound of its late rate exceeds the overall rate."""
    out = {}
    for name, key, minimum in [("sellers", "seller_performance", MIN_SELLER_ORDERS),
                               ("regions", "regional_performance", 100),
                               ("categories", "category_performance", 100)]:
        df = sql[key].query("orders >= @minimum").copy()
        df["late_rate_lower95"] = wilson_lower(df.late_orders, df.orders)
        df["high_risk"] = df.late_rate_lower95 > overall
        out[name] = df.sort_values("late_rate_lower95", ascending=False)
    return out


def kpis(orders: pd.DataFrame) -> dict:
    late = orders[orders.is_late == 1]
    return {"delivered_orders": len(orders), "late_orders": len(late), "late_rate": float(orders.is_late.mean()),
            "median_delivery_days": float(orders.delivery_days.median()),
            "average_review": float(orders.review_score.mean()),
            "total_order_value": float(orders.order_value.sum()), "late_order_value": float(late.order_value.sum())}


def memo(k: dict, stat: dict, risk: dict, model: dict, synthetic: bool) -> str:
    def top(name, col, n=3):
        df = risk[name][risk[name].high_risk].head(n)
        return "; ".join(f"{r[col]} ({r.late_rate:.1%} of {int(r.orders)})" for _, r in df.iterrows()) or "none"

    lines = ["# Business memo: late delivery and review scores", ""]
    if synthetic:
        lines += ["**SYNTHETIC DEMO DATA. These are not business findings.**", ""]
    lines += ["## Question", "Are late deliveries associated with lower review scores, and where is lateness concentrated?",
              "", "## Method",
              f"{k['delivered_orders']:,} delivered orders. Late means delivered on a later date than estimated. "
              "Mann-Whitney U (primary), Welch t-test (sensitivity), stratified comparisons, chronological model test.",
              "", "## Findings",
              f"- {k['late_orders']:,} orders were late ({k['late_rate']:.1%})."]
    if "error" in stat:
        lines.append(f"- {stat['error']}")
    else:
        lo, hi = stat["mean_difference_ci95"]
        dlo, dhi = stat["cliffs_delta_ci95"]
        lines += [
            f"- Mean score: {stat['mean_late']:.2f} late vs {stat['mean_on_time']:.2f} on time; difference "
            f"{stat['mean_difference']:.2f} (95% CI {lo:.2f} to {hi:.2f}).",
            f"- Effect size: Cliff's delta {stat['cliffs_delta']:.2f} (95% CI {dlo:.2f} to {dhi:.2f}), "
            f"Hedges' g {stat['hedges_g']:.2f}; one-sided Mann-Whitney p "
            + ("< 1e-300." if stat['mann_whitney_p'] < 1e-300 else f"= {stat['mann_whitney_p']:.3g}."),
            f"- Scores of 1-2 stars: {stat['negative_share_late']:.1%} late vs {stat['negative_share_on_time']:.1%} on time."]
        after = stat["reviews_created_after_delivery"]
        if after["mean_difference"] is not None:
            lines.append(f"- Counting only reviews requested on or after delivery, the difference is "
                         f"{after['mean_difference']:.2f} ({after['n_late']:,} late orders, median {after['median_days_late_after']:.0f} "
                         f"days late against {after['median_days_late_all']:.0f} for all late orders). Much of the headline gap "
                         "comes from surveys answered while the parcel was still missing; this subset is also selective.")
    t = model["test"]
    lines += [f"- High-risk states: {top('regions', 'customer_state')}.",
              f"- High-risk categories: {top('categories', 'category')}.",
              f"- High-risk sellers: {int(risk['sellers'].high_risk.sum())} with at least {MIN_SELLER_ORDERS} orders.",
              f"- Order value on late orders: BRL {k['late_order_value']:,.0f}. This is exposure, not lost revenue.",
              f"- Model ({model['selected']}) on test: PR-AUC {t['pr_auc']:.3f} against a late rate of "
              f"{t['late_rate']:.3f}; precision {t['precision']:.2f}, recall {t['recall']:.2f}."
              + (" This is too weak to drive individual order decisions." if t['precision'] < 0.3 else ""),
              "", "## Recommendations (proposals to test, not proven fixes)",
              "1. Review carriers and delivery estimates for the listed states first.",
              "2. Audit handling times with flagged sellers, prioritised by number of late orders.",
              "3. Contact customers before the estimated date passes, and measure the effect with an A/B test.",
              "4. Do not automate decisions from the model unless its test precision and recall justify the cost.",
              "", "## Caveats",
              "Observational data: association is not causation. Product category, seller, region, freight and "
              "season can confound. Stratification reduces but does not remove this. Reviews are voluntary and "
              "can be sent before a late parcel arrives. Only delivered orders are analysed, so lost and "
              "cancelled orders are missing. Historical data may not describe current operations.", ""]
    return "\n".join(lines)
