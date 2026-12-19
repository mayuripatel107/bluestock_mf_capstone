"""Central paths, constants and small DB helpers (pathlib => cross-platform)."""
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "db" / "bluestock_mf.db"
CHARTS, REPORTS, SQL_DIR = ROOT / "reports" / "charts", ROOT / "reports", ROOT / "sql"
RISK_FREE = 0.065      # RBI repo-rate proxy (annual)
TRADING_DAYS = 252

for _d in (RAW / "live", PROC, DB_PATH.parent, CHARTS):
    _d.mkdir(parents=True, exist_ok=True)


def get_engine():
    return create_engine(f"sqlite:///{DB_PATH}")


def read_table(name, parse_dates=None):
    """Load a whole table from the SQLite database."""
    return pd.read_sql(f"SELECT * FROM {name}", get_engine(), parse_dates=parse_dates)
