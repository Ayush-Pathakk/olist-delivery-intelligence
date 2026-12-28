"""Run the whole analysis: python run_pipeline.py [--data-dir DIR] [--output-dir DIR] [--synthetic]."""
import argparse
import json
import platform
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")

from src.business_analysis import kpis, memo, risk_tables
from src.config import ROOT, SEED
from src.data_loader import DataError, load_tables
from src.database import run_sql
from src.eda import make_figures
from src.evaluate import error_analysis, importance, metrics, save_plots
from src.features import FEATURES, build_features
from src.preprocessing import prepare_orders
from src.statistics import compare_reviews
from src.train import chronological_split, train_models


def run(data_dir: Path, out_dir: Path, synthetic: bool = False) -> dict:
    artifacts, reports = Path(out_dir) / "artifacts", Path(out_dir) / "reports"
    artifacts.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    # results.json marks a complete run, so remove any stale one first.
    (artifacts / "results.json").unlink(missing_ok=True)

    print("1/5 Loading and validating data")
    tables, quality = load_tables(data_dir)
    print("2/5 SQL analysis")
    base, sql = run_sql(tables, artifacts / "olist.db")
    orders, exclusions = prepare_orders(base)
    if orders.empty:
        raise DataError("No delivered orders with valid dates were found.")
    print("3/5 Exploratory analysis and statistics")
    make_figures(orders, sql, reports / "figures")
    stat = compare_reviews(orders)
    print("4/5 Modelling (usually the slowest step)")
    X, y = build_features(orders, tables), orders.is_late
    masks, split = chronological_split(orders)
    models, val, best = train_models(X, y, masks)
    threshold = val[best]["threshold"]
    test = masks["test"]
    prob = models[best].predict_proba(X[test])[:, 1]
    dummy_prob = models["dummy"].predict_proba(X[test])[:, 1]
    validation = {n: metrics(y[masks["validation"]], m.predict_proba(X[masks["validation"]])[:, 1],
                             val[n]["threshold"]) for n, m in models.items()}
    model_info = {"selected": best, "split": split, "validation": validation,
                  "test": metrics(y[test], prob, threshold),
                  "test_dummy": metrics(y[test], dummy_prob, val["dummy"]["threshold"])}
    save_plots(y[test], prob, threshold, reports / "figures", best)
    importance(models[best], X[masks["validation"]], y[masks["validation"]]).to_csv(
        artifacts / "feature_importance.csv", index=False)
    error_analysis(orders[test], prob, threshold).to_csv(artifacts / "error_analysis.csv", index=False)
    joblib.dump({"model": models[best], "threshold": threshold, "features": FEATURES, "seed": SEED},
                artifacts / "model.joblib", compress=3)

    print("5/5 Business analysis")
    k = kpis(orders)
    risk = risk_tables(sql, k["late_rate"])
    for name, df in sql.items():
        df.to_csv(artifacts / f"{name}.csv", index=False)
    for name, df in risk.items():
        df.to_csv(artifacts / f"risk_{name}.csv", index=False)
    (reports / "business_memo.md").write_text(memo(k, stat, risk, model_info, synthetic), encoding="utf-8")
    results = {"synthetic": synthetic, "python": platform.python_version(), "kpis": k, "statistics": stat,
               "model": model_info, "exclusions": exclusions, "data_quality": quality}
    (artifacts / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Done. Reports: {reports}")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--output-dir", type=Path, default=ROOT)
    parser.add_argument("--synthetic", action="store_true", help="label outputs as synthetic demo results")
    args = parser.parse_args()
    synthetic = args.synthetic or (args.data_dir / "SYNTHETIC.txt").exists()
    if synthetic and args.output_dir.resolve() == ROOT:
        args.output_dir = ROOT / "demo_output"
    try:
        run(args.data_dir, args.output_dir, synthetic)
    except DataError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
