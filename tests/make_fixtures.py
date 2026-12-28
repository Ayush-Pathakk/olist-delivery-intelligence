"""Write a small SYNTHETIC dataset in the Olist layout. For tests and demos only."""
from pathlib import Path

import numpy as np
import pandas as pd


def make(out: Path, n: int = 800, seed: int = 42) -> Path:
    rng = np.random.default_rng(seed)
    out.mkdir(parents=True, exist_ok=True)
    states = np.array(["SP", "RJ", "MG", "BA"])
    ids = np.arange(n)
    bought = pd.Series(pd.Timestamp("2017-01-01") + pd.to_timedelta(np.sort(rng.integers(0, 500, n)), unit="D")
                       + pd.Timedelta(hours=10))
    estimated = bought.dt.normalize() + pd.to_timedelta(rng.integers(10, 25, n), unit="D")
    late = rng.random(n) < 0.18
    delivered = estimated + pd.to_timedelta(np.where(late, rng.integers(1, 10, n), -rng.integers(0, 8, n)), unit="D") \
        + pd.Timedelta(hours=12)
    fmt = "%Y-%m-%d %H:%M:%S"
    order = [f"o{i}" for i in ids]
    tables = {
        "olist_orders_dataset": dict(order_id=order, customer_id=[f"c{i}" for i in ids], order_status="delivered",
                                     order_purchase_timestamp=bought.dt.strftime(fmt),
                                     order_delivered_customer_date=delivered.dt.strftime(fmt),
                                     order_estimated_delivery_date=estimated.dt.strftime(fmt)),
        "olist_order_items_dataset": dict(order_id=order, order_item_id=1, product_id=[f"p{i % 40}" for i in ids],
                                          seller_id=[f"s{i % 12}" for i in ids],
                                          price=rng.uniform(10, 300, n).round(2),
                                          freight_value=rng.uniform(5, 50, n).round(2)),
        "olist_order_payments_dataset": dict(order_id=order, payment_sequential=1, payment_type="credit_card",
                                             payment_value=rng.uniform(10, 350, n).round(2)),
        "olist_order_reviews_dataset": dict(review_id=[f"r{i}" for i in ids], order_id=order,
                                            review_score=np.where(late, rng.integers(1, 4, n), rng.integers(3, 6, n)),
                                            review_creation_date=(delivered + pd.Timedelta(days=1)).dt.strftime(fmt),
                                            review_answer_timestamp=(delivered + pd.Timedelta(days=2)).dt.strftime(fmt)),
        "olist_customers_dataset": dict(customer_id=[f"c{i}" for i in ids], customer_zip_code_prefix=(ids % 4).astype(str),
                                        customer_state=states[ids % 4]),
        "olist_sellers_dataset": dict(seller_id=[f"s{i}" for i in range(12)],
                                      seller_zip_code_prefix=(np.arange(12) % 4).astype(str),
                                      seller_state=states[np.arange(12) % 4]),
        "olist_products_dataset": dict(product_id=[f"p{i}" for i in range(40)], product_category_name="brinquedos",
                                       product_weight_g=rng.integers(100, 5000, 40), product_length_cm=20,
                                       product_height_cm=10, product_width_cm=15),
        "olist_geolocation_dataset": dict(geolocation_zip_code_prefix=["0", "1", "2", "3"],
                                          geolocation_lat=[-23.5, -22.9, -19.9, -12.9],
                                          geolocation_lng=[-46.6, -43.2, -43.9, -38.5]),
        "product_category_name_translation": dict(product_category_name=["brinquedos"],
                                                  product_category_name_english=["toys"]),
    }
    for name, data in tables.items():
        pd.DataFrame(data).to_csv(out / f"{name}.csv", index=False)
    (out / "SYNTHETIC.txt").write_text("Synthetic data for automated tests only. Not Olist data.\n")
    return out


if __name__ == "__main__":
    make(Path(__file__).parent / "fixtures" / "synthetic")
