from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
TRAIN_FRAC, VAL_FRAC = 0.60, 0.20
MIN_SELLER_ORDERS = 30
