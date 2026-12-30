from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parents[1]


def test_public_snapshot_is_aggregate_only():
    for p in (ROOT / "demo_data").glob("*.csv"):
        df = pd.read_csv(p)
        assert not {"order_id", "customer_id", "seller_id"}.intersection(df.columns)
        if "orders" in df.columns:
            assert (df.orders >= 100).all()
        if "eligible_sellers" in df.columns:
            assert (df.eligible_sellers >= 10).all()
    assert not list((ROOT / "demo_data").glob("*.db"))
    assert not list((ROOT / "demo_data").glob("*.joblib"))


def test_public_demo_filters():
    app = AppTest.from_file(str(ROOT / "demo.py"), default_timeout=60).run()
    assert not app.exception
    app.sidebar.radio[0].set_value("Overview").run()
    app.main.select_slider[0].set_value(("2017-01", "2017-03")).run()
    assert not app.exception and any(m.label == "Orders in selected months" and m.value == "4,949" for m in app.metric)
    app.sidebar.radio[0].set_value("Risk explorer").run()
    app.main.selectbox[0].set_value(500).run()
    app.main.toggle[0].set_value(True).run()
    assert not app.exception
    app.main.radio[0].set_value("Product category").run()
    assert not app.exception
    app.main.radio[0].set_value("Seller state").run()
    assert not app.exception
    app.sidebar.radio[0].set_value("Review evidence").run()
    app.main.radio[1].set_value("Reviews created on/after delivery").run()
    assert not app.exception and any(m.label == "Mean difference" and m.value == "-0.76 stars" for m in app.metric)
    app.sidebar.radio[0].set_value("Model audit").run()
    assert not app.exception and any(m.label == "Test PR-AUC" and m.value == "0.0693" for m in app.metric)
    app.main.radio[0].set_value("Validation comparison").run()
    app.main.radio[1].set_value("recall").run()
    assert not app.exception
    app.sidebar.radio[0].set_value("How it works").run()
    app.main.selectbox[0].set_value("Regional performance").run()
    assert not app.exception
