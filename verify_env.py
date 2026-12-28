import importlib
import sqlite3
import sys

for name in ["pandas", "numpy", "scipy", "sklearn", "matplotlib", "seaborn", "streamlit", "joblib", "pytest"]:
    module = importlib.import_module(name)
    print(f"{name}=={module.__version__}")
sqlite3.connect(":memory:").execute("SELECT SUM(1) OVER ()").fetchone()
print(f"Python {sys.version.split()[0]}, SQLite {sqlite3.sqlite_version}: imports OK")
