from pathlib import Path

import matplotlib.pyplot as plt
import seaborn as sns


def _save(out: Path, name: str, title: str, xlabel: str, ylabel: str) -> None:
    plt.title(title)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.savefig(out / f"{name}.png", dpi=110, bbox_inches="tight")
    plt.close()


def make_figures(orders, sql: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    sns.histplot(orders.delivery_days.clip(upper=60), bins=60)
    _save(out, "delivery_days", "Delivery time (values above 60 shown at 60)", "Days", "Orders")

    monthly = sql["monthly_late_rate"]
    plt.figure(figsize=(10, 4))
    plt.plot(monthly.month, monthly.late_rate, marker="o")
    plt.xticks(rotation=90)
    _save(out, "monthly_late_rate", "Late-delivery rate by purchase month", "", "Late share")

    dist = sql["review_distribution"].assign(group=lambda d: d.is_late.map({0: "On time", 1: "Late"}))
    sns.barplot(dist, x="review_score", y="share", hue="group")
    _save(out, "review_scores", "Review scores: late vs on time", "Score", "Share of group")

    region = sql["regional_performance"]
    plt.figure(figsize=(10, 4))
    sns.barplot(region, x="customer_state", y="late_rate", color="#4c72b0")
    _save(out, "regional_late_rate", "Late rate by customer state (check counts: some are small)", "", "Late share")

    sellers = sql["seller_performance"].query("orders >= 30")
    sns.scatterplot(sellers, x="orders", y="late_rate", alpha=0.5)
    plt.xscale("log")
    _save(out, "sellers", "Sellers with at least 30 orders", "Orders", "Late share")

    sns.boxplot(x=orders.is_late.map({0: "On time", 1: "Late"}),
                y=orders.freight_value.clip(upper=orders.freight_value.quantile(0.99)))
    _save(out, "freight", "Freight cost per order (top 1% clipped)", "", "BRL")
