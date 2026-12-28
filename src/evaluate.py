from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (ConfusionMatrixDisplay, PrecisionRecallDisplay, average_precision_score,
                             confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score)

from .config import SEED
from .data_loader import DataError


def metrics(y, prob, threshold: float) -> dict:
    pred = (prob >= threshold).astype(int)
    return {"pr_auc": float(average_precision_score(y, prob)), "roc_auc": float(roc_auc_score(y, prob)),
            "precision": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)),
            "f1": float(f1_score(y, pred, zero_division=0)), "threshold": float(threshold),
            "late_rate": float(y.mean()),
            "confusion_matrix": confusion_matrix(y, pred, labels=[0, 1]).tolist()}


def importance(model, X, y) -> pd.DataFrame:
    """Permutation importance on validation data (drop in PR-AUC)."""
    if len(X) > 5000:
        X = X.sample(5000, random_state=SEED)
        y = y.loc[X.index]
    res = permutation_importance(model, X, y, scoring="average_precision", n_repeats=5,
                                 random_state=SEED, n_jobs=1)
    return pd.DataFrame({"feature": X.columns, "importance": res.importances_mean,
                         "std": res.importances_std}).sort_values("importance", ascending=False)


def error_analysis(orders: pd.DataFrame, prob, threshold: float) -> pd.DataFrame:
    df = orders[["customer_state", "is_late"]].copy()
    df["pred"] = (prob >= threshold).astype(int)
    df["missed"] = ((df.is_late == 1) & (df.pred == 0)).astype(int)
    df["false_alarm"] = ((df.is_late == 0) & (df.pred == 1)).astype(int)
    return (df.groupby("customer_state")
              .agg(orders=("is_late", "size"), late=("is_late", "sum"),
                   missed_late=("missed", "sum"), false_alarms=("false_alarm", "sum"))
              .sort_values("orders", ascending=False).reset_index())


def save_plots(y, prob, threshold, out: Path, name: str) -> None:
    PrecisionRecallDisplay.from_predictions(y, prob, name=name)
    plt.axhline(y.mean(), ls="--", c="grey")
    plt.title("Test precision-recall (dashed: late rate)")
    plt.savefig(out / "precision_recall.png", dpi=110, bbox_inches="tight")
    plt.close()
    ConfusionMatrixDisplay.from_predictions(y, (prob >= threshold).astype(int), display_labels=["On time", "Late"])
    plt.title("Test confusion matrix")
    plt.savefig(out / "confusion_matrix.png", dpi=110, bbox_inches="tight")
    plt.close()


def load_model(path: Path) -> dict:
    if not Path(path).exists():
        raise DataError(f"No model found at {path}. Run python run_pipeline.py first.")
    return joblib.load(path)


def predict(bundle: dict, X: pd.DataFrame) -> pd.DataFrame:
    prob = bundle["model"].predict_proba(X[bundle["features"]])[:, 1]
    return pd.DataFrame({"late_score": prob, "flag": (prob >= bundle["threshold"]).astype(int)})
