import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import SEED, TRAIN_FRAC, VAL_FRAC
from .data_loader import DataError
from .features import CATEGORICAL, NUMERIC


def chronological_split(orders: pd.DataFrame) -> tuple[dict, dict]:
    """Boolean masks by purchase time.

    Train/validation orders are also dropped if their outcome was not yet known when the next
    period began (known at delivery, or once the estimated date has passed).
    """
    ts = orders.order_purchase_timestamp
    t_val, t_test = ts.quantile([TRAIN_FRAC, TRAIN_FRAC + VAL_FRAC], interpolation="lower")
    overdue = orders.order_estimated_delivery_date.dt.normalize() + pd.Timedelta(days=1)
    known = orders.order_delivered_customer_date.where(orders.order_delivered_customer_date < overdue, overdue)
    masks = {"train": (ts < t_val) & (known < t_val),
             "validation": (ts >= t_val) & (ts < t_test) & (known < t_test),
             "test": ts >= t_test}
    info = {}
    for name, m in masks.items():
        part = orders[m]
        if part.is_late.nunique() < 2:
            raise DataError(f"The {name} period does not contain both late and on-time orders; "
                            "more data is needed to train a model.")
        info[name] = {"rows": int(m.sum()), "late_rate": float(part.is_late.mean()),
                      "from": str(part.order_purchase_timestamp.min().date()),
                      "to": str(part.order_purchase_timestamp.max().date())}
    info["purged_unknown_outcome"] = int(len(orders) - sum(int(m.sum()) for m in masks.values()))
    return masks, info


def make_models() -> dict:
    def pipe(model, scale):
        num = [SimpleImputer(strategy="median", add_indicator=True)] + ([StandardScaler()] if scale else [])
        prep = ColumnTransformer([
            ("num", make_pipeline(*num), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20), CATEGORICAL)])
        return Pipeline([("prep", prep), ("model", model)])

    return {
        "dummy": pipe(DummyClassifier(strategy="prior"), False),
        "logistic_regression": pipe(LogisticRegression(class_weight="balanced", max_iter=2000,
                                                       random_state=SEED), True),
        "random_forest": pipe(RandomForestClassifier(n_estimators=200, min_samples_leaf=20,
                                                     class_weight="balanced_subsample", n_jobs=-1,
                                                     random_state=SEED), False),
    }


def best_f1_threshold(y, prob) -> float:
    precision, recall, thresholds = precision_recall_curve(y, prob)
    f1 = 2 * precision[:-1] * recall[:-1] / np.maximum(precision[:-1] + recall[:-1], 1e-12)
    return float(thresholds[np.argmax(f1)])


def train_models(X: pd.DataFrame, y: pd.Series, masks: dict) -> tuple[dict, dict, str]:
    """Fit on train; choose thresholds and the winner on validation only."""
    fitted, val = {}, {}
    for name, model in make_models().items():
        model.fit(X[masks["train"]], y[masks["train"]])
        prob = model.predict_proba(X[masks["validation"]])[:, 1]
        fitted[name] = model
        val[name] = {"threshold": best_f1_threshold(y[masks["validation"]], prob),
                     "pr_auc": float(average_precision_score(y[masks["validation"]], prob))}
    best = max((n for n in fitted if n != "dummy"), key=lambda n: val[n]["pr_auc"])
    return fitted, val, best
