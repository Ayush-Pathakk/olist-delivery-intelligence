import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from run_pipeline import main
from src.data_loader import DataError, load_tables
from src.database import run_sql
from src.evaluate import load_model, predict
from src.features import FEATURES, build_features
from src.preprocessing import late_flag
from src.statistics import cliffs_delta, hedges_g, welch_ci
from src.train import chronological_split

APP = str(Path(__file__).parents[1] / "app.py")


def edit(path, fn):
    fn(pd.read_csv(path, dtype=str)).to_csv(path, index=False)


def test_missing_file_is_named(data_dir):
    (data_dir / "olist_sellers_dataset.csv").unlink()
    with pytest.raises(DataError, match="olist_sellers_dataset.csv"):
        load_tables(data_dir)


def test_missing_column(data_dir):
    edit(data_dir / "olist_orders_dataset.csv", lambda d: d.drop(columns="order_status"))
    with pytest.raises(DataError, match="order_status"):
        load_tables(data_dir)


def test_malformed_timestamps_and_duplicates(data_dir):
    def damage(d):
        d.loc[0, "order_purchase_timestamp"] = "not a date"
        return pd.concat([d, d.iloc[[1]]])
    edit(data_dir / "olist_orders_dataset.csv", damage)
    tables, quality = load_tables(data_dir)
    assert quality["orders"]["malformed_timestamps"] == 1
    assert quality["orders"]["duplicates_removed"] == 1
    assert tables["orders"].order_id.is_unique


def test_joins_do_not_multiply_rows(data_dir, tmp_path):
    edit(data_dir / "olist_order_items_dataset.csv",
         lambda d: pd.concat([d, d.iloc[[0]].assign(order_item_id="2", price="100", freight_value="5")]))
    edit(data_dir / "olist_order_reviews_dataset.csv",
         lambda d: pd.concat([d, d.iloc[[0]].assign(review_id="extra", review_score="5",
                                                    review_answer_timestamp="2030-01-01 00:00:00")]))
    tables, _ = load_tables(data_dir)
    base, _ = run_sql(tables, tmp_path / "j.db")
    assert len(base) == len(tables["orders"]) and base.order_id.is_unique
    row = base.set_index("order_id").loc["o0"]
    items = tables["items"].query("order_id == 'o0'")
    assert row.order_value == pytest.approx(items.price.sum())
    assert row.n_items == 2 and row.review_score == 5


def test_late_flag_uses_calendar_dates():
    estimated = pd.Series(pd.to_datetime(["2018-01-10"] * 3))
    delivered = pd.Series(pd.to_datetime(["2018-01-09 10:00", "2018-01-10 23:59", "2018-01-11 00:01"]))
    assert late_flag(delivered, estimated).tolist() == [0, 0, 1]


def test_sql_and_python_agree_on_lateness(loaded):
    _, _, sql, orders = loaded
    assert sql["regional_performance"].late_orders.sum() == orders.is_late.sum()


def test_statistics_functions():
    assert cliffs_delta([1, 1], [2, 2]) == -1
    assert cliffs_delta([1, 2], [1, 2]) == 0
    assert hedges_g([1, 2, 3], [4, 5, 6]) < 0
    diff, low, high = welch_ci([1, 2, 3, 4], [3, 4, 5, 6])
    assert diff == -2 and low < diff < high


def test_features_ignore_post_order_information(loaded):
    tables, _, _, orders = loaded
    before = build_features(orders, tables)
    changed = orders.copy()
    changed["order_delivered_customer_date"] += pd.Timedelta(days=99)
    changed["review_score"], changed["is_late"], changed["delivery_days"] = 1, 1, 999
    changed["review_creation_date"] = pd.NaT
    pd.testing.assert_frame_equal(before, build_features(changed, tables))
    assert list(before.columns) == FEATURES and len(before) == len(orders)


def test_split_is_chronological_without_future_labels(loaded):
    orders = loaded[3]
    masks, _ = chronological_split(orders)
    ts = orders.order_purchase_timestamp
    assert ts[masks["train"]].max() < ts[masks["validation"]].min()
    assert ts[masks["validation"]].max() < ts[masks["test"]].min()
    on_time = masks["train"] & (orders.is_late == 0)
    assert orders.order_delivered_customer_date[on_time].max() < ts[masks["validation"]].min()


def test_pipeline_model_and_predictions(pipeline_output, loaded):
    results = json.loads((pipeline_output / "artifacts" / "results.json").read_text())
    assert results["synthetic"] and results["model"]["selected"] in {"logistic_regression", "random_forest"}
    assert "SYNTHETIC" in (pipeline_output / "reports" / "business_memo.md").read_text()
    assert (pipeline_output / "reports" / "figures" / "confusion_matrix.png").stat().st_size > 0
    bundle = load_model(pipeline_output / "artifacts" / "model.joblib")
    X = build_features(loaded[3], loaded[0]).head(20)
    out = predict(bundle, X)
    assert len(out) == 20 and out.late_score.between(0, 1).all() and set(out.flag) <= {0, 1}
    assert np.allclose(out.late_score, predict(bundle, X).late_score)


def test_missing_model(tmp_path):
    with pytest.raises(DataError, match=r"python run_pipeline\.py"):
        load_model(tmp_path / "none.joblib")


def test_cli_reports_missing_data(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["x", "--data-dir", str(tmp_path), "--output-dir", str(tmp_path)])
    assert main() == 1
    assert "Missing 9 CSV" in capsys.readouterr().err


def test_dashboard_pages_render(pipeline_output, monkeypatch):
    monkeypatch.setenv("OLIST_OUTPUT_DIR", str(pipeline_output))
    app = AppTest.from_file(APP, default_timeout=60).run()
    for page in app.sidebar.radio[0].options:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page


def test_dashboard_without_artifacts(tmp_path, monkeypatch):
    monkeypatch.setenv("OLIST_OUTPUT_DIR", str(tmp_path))
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception and "python run_pipeline.py" in app.warning[0].value
