from pathlib import Path

import pandas as pd


class DataError(Exception):
    """Raised for missing or invalid input data; the message is meant for users."""


# table: (file name, required columns, timestamp columns, numeric columns, unique key)
SCHEMAS = {
    "orders": ("olist_orders_dataset.csv",
               ["order_id", "customer_id", "order_status"],
               ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"],
               [], ["order_id"]),
    "items": ("olist_order_items_dataset.csv", ["order_id", "order_item_id", "product_id", "seller_id"],
              [], ["price", "freight_value"], ["order_id", "order_item_id"]),
    "payments": ("olist_order_payments_dataset.csv", ["order_id", "payment_sequential", "payment_type"],
                 [], ["payment_value"], ["order_id", "payment_sequential"]),
    "reviews": ("olist_order_reviews_dataset.csv", ["review_id", "order_id"],
                ["review_creation_date", "review_answer_timestamp"], ["review_score"], ["review_id", "order_id"]),
    "customers": ("olist_customers_dataset.csv",
                  ["customer_id", "customer_zip_code_prefix", "customer_state"], [], [], ["customer_id"]),
    "sellers": ("olist_sellers_dataset.csv",
                ["seller_id", "seller_zip_code_prefix", "seller_state"], [], [], ["seller_id"]),
    "products": ("olist_products_dataset.csv", ["product_id", "product_category_name"], [],
                 ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"],
                 ["product_id"]),
    "geolocation": ("olist_geolocation_dataset.csv", ["geolocation_zip_code_prefix"], [],
                    ["geolocation_lat", "geolocation_lng"], None),
    "translation": ("product_category_name_translation.csv",
                    ["product_category_name", "product_category_name_english"], [], [],
                    ["product_category_name"]),
}


def load_tables(data_dir: Path) -> tuple[dict, dict]:
    """Return (tables, quality_report)."""
    data_dir = Path(data_dir)
    found = {p.name.lower(): p for p in data_dir.rglob("*.csv")}
    missing = [s[0] for s in SCHEMAS.values() if s[0] not in found]
    if missing:
        raise DataError(
            f"Missing {len(missing)} CSV file(s) in {data_dir}:\n  " + "\n  ".join(missing)
            + "\nDownload from https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"
            + " and unzip into data/raw/.")
    tables, quality = {}, {}
    for name, (fname, required, dates, numbers, key) in SCHEMAS.items():
        try:
            df = pd.read_csv(found[fname], encoding="utf-8-sig", dtype=str)
        except Exception as exc:
            raise DataError(f"Cannot read {fname}: {exc}") from exc
        absent = [c for c in required + dates + numbers if c not in df.columns]
        if absent:
            raise DataError(f"{fname} is missing column(s): {', '.join(absent)}")
        if df.empty:
            raise DataError(f"{fname} has no data rows.")
        info = {"rows": len(df), "malformed_timestamps": 0, "invalid_numbers": 0}
        for col in dates:
            parsed = pd.to_datetime(df[col], format="%Y-%m-%d %H:%M:%S", errors="coerce")
            info["malformed_timestamps"] += int((parsed.isna() & df[col].notna()).sum())
            df[col] = parsed
        for col in numbers:
            parsed = pd.to_numeric(df[col], errors="coerce")
            bad = parsed.isna() & df[col].notna()
            if bad.all():
                raise DataError(f"{fname}: column {col} is not numeric.")
            info["invalid_numbers"] += int(bad.sum())
            df[col] = parsed
        before = len(df)
        df = df.drop_duplicates()
        if key:
            df = df.drop_duplicates(subset=key, keep="last")
        info["duplicates_removed"] = before - len(df)
        tables[name], quality[name] = df.reset_index(drop=True), info
    return tables, quality
