"""Export only publication-safe aggregates from a completed local Olist run."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent


def export(source=ROOT / "artifacts", target=ROOT / "demo_data"):
    source, target = Path(source), Path(target)
    results = json.loads((source / "results.json").read_text(encoding="utf-8"))
    if results.get("synthetic") is not False:
        raise ValueError("This snapshot must come from the real historical analysis.")
    target.mkdir(exist_ok=True)
    # All records in these sections are summary statistics, never order-level rows.
    public = {name: results[name] for name in ("synthetic", "kpis", "statistics", "model", "exclusions")}
    (target / "results.json").write_text(json.dumps(public, indent=2) + "\n", encoding="utf-8")
    files = {
        "monthly_late_rate": ["month", "orders", "late_orders", "late_rate"],
        "risk_regions": ["customer_state", "orders", "late_orders", "late_rate", "avg_delivery_days",
                         "avg_freight", "avg_review", "late_rate_lower95", "high_risk"],
        "risk_categories": ["category", "orders", "late_orders", "late_rate", "avg_review",
                            "late_rate_lower95", "high_risk"],
        "review_distribution": ["is_late", "review_score", "orders", "share"],
        "feature_importance": ["feature", "importance", "std"],
        "error_analysis": ["customer_state", "orders", "late", "missed_late", "false_alarms"],
    }
    for name, columns in files.items():
        df = pd.read_csv(source / f"{name}.csv", usecols=columns)
        if "orders" in columns:
            df = df[df.orders >= 100]
        df[columns].to_csv(target / f"{name}.csv", index=False)
    # Do not publish individual seller identifiers or seller-level rows.
    sellers = pd.read_csv(source / "risk_sellers.csv", usecols=["seller_state", "high_risk"])
    states = sellers.groupby("seller_state").high_risk.agg(eligible_sellers="size", high_risk_sellers="sum")
    states = states[states.eligible_sellers >= 10]
    states.to_csv(target / "seller_state_risk.csv")
    print(f"Exported aggregate-only snapshot to {target}")


if __name__ == "__main__":
    export()
