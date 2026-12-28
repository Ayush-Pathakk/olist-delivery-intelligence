"""Order-placement features. Nothing here may use information created after purchase."""
import numpy as np
import pandas as pd

NUMERIC = ["order_value", "freight_value", "n_items", "n_sellers", "weight_g", "volume_cm3",
           "max_dim_cm", "estimated_days", "distance_km", "same_state",
           "purchase_month", "purchase_weekday", "purchase_hour"]
CATEGORICAL = ["customer_state", "seller_state", "category"]
FEATURES = NUMERIC + CATEGORICAL


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def build_features(orders: pd.DataFrame, tables: dict) -> pd.DataFrame:
    """Return exactly FEATURES, in the same row order as `orders`."""
    prod = tables["items"][["order_id", "product_id"]].merge(tables["products"], on="product_id", how="left")
    dims = ["product_length_cm", "product_height_cm", "product_width_cm"]
    prod["volume_cm3"] = prod[dims].prod(axis=1, min_count=3)
    prod["max_dim_cm"] = prod[dims].max(axis=1)
    grouped = prod.groupby("order_id")
    phys = pd.DataFrame({"weight_g": grouped.product_weight_g.sum(min_count=1),
                         "volume_cm3": grouped.volume_cm3.sum(min_count=1),
                         "max_dim_cm": grouped.max_dim_cm.max()})
    df = orders.join(phys, on="order_id")

    geo = tables["geolocation"]
    geo = geo[geo.geolocation_lat.between(-35, 6) & geo.geolocation_lng.between(-75, -30)]
    geo = geo.groupby("geolocation_zip_code_prefix")[["geolocation_lat", "geolocation_lng"]].median()
    cust = geo.reindex(df.customer_zip_code_prefix)
    sell = geo.reindex(df.seller_zip_code_prefix)
    df["distance_km"] = haversine_km(cust.geolocation_lat.values, cust.geolocation_lng.values,
                                     sell.geolocation_lat.values, sell.geolocation_lng.values)
    ts = df.order_purchase_timestamp
    df["estimated_days"] = (df.order_estimated_delivery_date - ts.dt.normalize()).dt.days
    df["same_state"] = (df.customer_state == df.seller_state).astype(int)
    df["purchase_month"], df["purchase_weekday"], df["purchase_hour"] = ts.dt.month, ts.dt.dayofweek, ts.dt.hour
    out = df[FEATURES].copy()
    out[NUMERIC] = out[NUMERIC].astype(float)
    out[CATEGORICAL] = out[CATEGORICAL].fillna("unknown").astype(str)
    return out.reset_index(drop=True)
