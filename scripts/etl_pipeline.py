"""Master ETL: extract 10 raw CSVs -> clean/validate -> load SQLite star schema.

Run:  python scripts/etl_pipeline.py
"""
import logging

import pandas as pd

from config import DB_PATH, PROC, RAW, REPORTS, SQL_DIR, get_engine

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
log = logging.getLogger("etl")

FILES = {
    "fund_master": "01_fund_master.csv", "nav": "02_nav_history.csv", "aum": "03_aum_by_fund_house.csv",
    "sip": "04_monthly_sip_inflows.csv", "category": "05_category_inflows.csv",
    "folio": "06_industry_folio_count.csv", "perf": "07_scheme_performance.csv",
    "tx": "08_investor_transactions.csv", "portfolio": "09_portfolio_holdings.csv",
    "bench": "10_benchmark_indices.csv",
}
TX_TYPES = {"sip": "SIP", "lumpsum": "Lumpsum", "lump sum": "Lumpsum", "redemption": "Redemption", "redeem": "Redemption"}
report = []


def note(msg):
    log.info(msg)
    report.append(msg)


def extract():
    """Read every raw CSV (AMFI codes kept as text)."""
    data = {}
    for key, fname in FILES.items():
        data[key] = pd.read_csv(RAW / fname, dtype={"amfi_code": str})
        note(f"{fname}: shape={data[key].shape}, nulls={int(data[key].isna().sum().sum())}")
    return data


def clean_nav(df, valid_codes):
    """Parse dates, drop duplicates/invalid NAV, reindex to business days and forward-fill holidays."""
    n0 = len(df)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", "nav"]).drop_duplicates(["amfi_code", "date"])
    df = df[(df["nav"] > 0) & df["amfi_code"].isin(valid_codes)]
    parts = []
    for code, g in df.groupby("amfi_code"):
        s = g.set_index("date")["nav"].sort_index()
        s = s.reindex(pd.bdate_range(s.index.min(), s.index.max())).ffill()
        parts.append(s.rename_axis("date").reset_index().assign(amfi_code=code))
    out = pd.concat(parts, ignore_index=True)
    out["daily_return_pct"] = (out.groupby("amfi_code")["nav"].pct_change() * 100).round(4)
    note(f"NAV: {n0} raw rows -> {len(out)} rows after cleaning/ffill")
    return out[["amfi_code", "date", "nav", "daily_return_pct"]]


def clean_transactions(df, valid_codes):
    """Standardise types, fix dates, validate amounts and KYC values."""
    n0 = len(df)
    df["transaction_type"] = df["transaction_type"].str.strip().str.lower().map(TX_TYPES)
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], format="mixed", errors="coerce")
    df["kyc_status"] = df["kyc_status"].str.strip().str.title()
    df.loc[~df["kyc_status"].isin(["Verified", "Pending"]), "kyc_status"] = "Unknown"
    df = df.dropna(subset=["transaction_type", "transaction_date", "amount_inr"]).drop_duplicates()
    df = df[(df["amount_inr"] > 0) & df["amfi_code"].isin(valid_codes)].reset_index(drop=True)
    df.insert(0, "tx_id", range(1, len(df) + 1))
    note(f"Transactions: {n0} -> {len(df)} rows; KYC counts {df['kyc_status'].value_counts().to_dict()}")
    return df


def clean_performance(df, as_of):
    """Numeric validation + data-quality flags."""
    num = [c for c in df.columns if c.endswith(("_pct", "_crore")) or c in ("alpha", "beta", "sharpe_ratio", "sortino_ratio")]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    df["negative_sharpe_flag"] = (df["sharpe_ratio"] < 0).astype(int)
    df["expense_flag"] = (~df["expense_ratio_pct"].between(0.1, 2.5)).astype(int)
    df["as_of_date"] = as_of
    note(f"Performance: {df['negative_sharpe_flag'].sum()} negative Sharpe, {df['expense_flag'].sum()} expense ratios outside 0.1-2.5%")
    return df


def build_dim_date(start, end):
    d = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    d["date_id"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"], d["month"], d["quarter"] = d["date"].dt.year, d["date"].dt.month, d["date"].dt.quarter
    d["is_weekday"] = (d["date"].dt.dayofweek < 5).astype(int)
    return d[["date_id", "date", "year", "month", "quarter", "is_weekday"]]


def transform(raw):
    codes = set(raw["fund_master"]["amfi_code"])
    missing = codes - set(raw["nav"]["amfi_code"])
    note(f"AMFI code validation: {len(codes)} master codes, {len(missing)} missing from NAV history {sorted(missing)}")
    t = {"dim_fund": raw["fund_master"]}
    t["fact_nav"] = clean_nav(raw["nav"], codes)
    t["dim_date"] = build_dim_date(t["fact_nav"]["date"].min(), t["fact_nav"]["date"].max())
    t["fact_transactions"] = clean_transactions(raw["tx"], codes)
    t["fact_performance"] = clean_performance(raw["perf"], t["fact_nav"]["date"].max())
    t["fact_portfolio"] = raw["portfolio"][raw["portfolio"]["amfi_code"].isin(codes)]
    t["fact_aum"] = raw["aum"]
    t["fact_sip_industry"] = raw["sip"]
    t["fact_category_inflows"] = raw["category"]
    t["fact_folio"] = raw["folio"]
    t["fact_benchmark"] = raw["bench"].drop_duplicates(["index_name", "date"])
    return t


def load(tables):
    """Create schema from sql/schema.sql and append every table."""
    DB_PATH.unlink(missing_ok=True)
    engine = get_engine()
    with engine.begin() as conn:
        for stmt in (SQL_DIR / "schema.sql").read_text().split(";"):
            if stmt.strip():
                conn.exec_driver_sql(stmt)
    for name, df in tables.items():
        df = df.copy()
        for c in df.select_dtypes("datetime64").columns:
            df[c] = df[c].dt.strftime("%Y-%m-%d")
        df.to_sql(name, engine, if_exists="append", index=False, chunksize=5000)
        df.to_csv(PROC / f"clean_{name}.csv", index=False)  # flat-file backup for Power BI / Tableau
        note(f"Loaded {name}: {len(df)} rows")


def main():
    load(transform(extract()))
    (REPORTS / "data_quality_report.txt").write_text("\n".join(report))
    log.info("ETL complete -> %s", DB_PATH)


if __name__ == "__main__":
    main()
