"""Simple fund recommender: top-N funds by Sharpe within the investor's risk grade.

Run:  python scripts/recommender.py Moderate        (Low | Moderate | High | Very High)
"""
import sys

from config import get_engine
import pandas as pd

RISK_LEVELS = ["Low", "Moderate", "High", "Very High"]


def recommend(risk_appetite, top_n=3):
    if risk_appetite not in RISK_LEVELS:
        raise ValueError(f"risk_appetite must be one of {RISK_LEVELS}")
    q = """SELECT f.scheme_name, f.category, p.risk_grade, p.sharpe_ratio, p.return_3yr_pct, p.expense_ratio_pct
           FROM fact_performance p JOIN dim_fund f USING (amfi_code)
           WHERE p.risk_grade = ? ORDER BY p.sharpe_ratio DESC LIMIT ?"""
    return pd.read_sql(q, get_engine(), params=(risk_appetite, top_n))


if __name__ == "__main__":
    level = " ".join(sys.argv[1:]) or "Moderate"
    print(f"Top 3 funds for a '{level}' risk appetite:\n")
    print(recommend(level).to_string(index=False))
