import json
import shutil
from pathlib import Path

import pytest

from run_pipeline import run
from src.data_loader import load_tables
from src.database import run_sql
from src.preprocessing import prepare_orders

FIXTURES = Path(__file__).parent / "fixtures" / "synthetic"


@pytest.fixture
def data_dir(tmp_path):
    """A writable copy of the fixtures (path contains a space on purpose)."""
    return Path(shutil.copytree(FIXTURES, tmp_path / "raw data"))


@pytest.fixture(scope="session")
def loaded(tmp_path_factory):
    tables, _ = load_tables(FIXTURES)
    base, sql = run_sql(tables, tmp_path_factory.mktemp("db") / "t.db")
    orders, _ = prepare_orders(base)
    return tables, base, sql, orders


@pytest.fixture(scope="session")
def pipeline_output(tmp_path_factory):
    out = tmp_path_factory.mktemp("out dir")
    run(FIXTURES, out, synthetic=True)
    return out
