import pandas as pd

DATES = ["order_purchase_timestamp", "order_delivered_customer_date",
         "order_estimated_delivery_date", "review_creation_date"]


def late_flag(delivered: pd.Series, estimated: pd.Series) -> pd.Series:
    """1 when delivery happens on a later calendar day than the estimate."""
    return (delivered.dt.normalize() > estimated.dt.normalize()).astype(int)


def prepare_orders(base: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = base.copy()
    for col in DATES:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    log = {"all_orders": len(df)}
    steps = [
        ("not_delivered_status", df.order_status == "delivered"),
        ("missing_dates", df[DATES[:3]].notna().all(axis=1)),
        ("delivered_before_purchase", ~(df.order_delivered_customer_date < df.order_purchase_timestamp)),
        ("no_items", df.n_items.notna()),
    ]
    keep = pd.Series(True, index=df.index)
    for label, ok in steps:
        log[f"excluded_{label}"] = int((keep & ~ok).sum())
        keep &= ok
    df = df[keep].copy()
    log["analysed_orders"] = len(df)
    log["analysed_without_review"] = int(df.review_score.isna().sum())
    df["is_late"] = late_flag(df.order_delivered_customer_date, df.order_estimated_delivery_date)
    df["delivery_days"] = (df.order_delivered_customer_date - df.order_purchase_timestamp).dt.total_seconds() / 86400
    return df.sort_values(["order_purchase_timestamp", "order_id"]).reset_index(drop=True), log
