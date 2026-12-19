# %% [markdown]
# # Fund performance analytics (Day 4)
# Returns, CAGR, Sharpe, Sortino, Alpha/Beta vs Nifty 100, max drawdown, VaR/CVaR, tracking error, scorecard.
# %%
import sys
from pathlib import Path

sys.path.append(str(Path.cwd().parent / "scripts"))  # lets the notebook import config
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from config import CHARTS, PROC, RISK_FREE, TRADING_DAYS, read_table

BENCH = "NIFTY100"


# %%
def load_prices():
    """Wide NAV table (date x amfi_code) and benchmark table aligned to the NAV dates."""
    nav = read_table("fact_nav", ["date"]).pivot(index="date", columns="amfi_code", values="nav")
    bench = read_table("fact_benchmark", ["date"]).pivot(index="date", columns="index_name", values="close_value")
    return nav, bench.reindex(nav.index).ffill()


def fund_metrics(prices, bench):
    """Per-fund risk/return metrics. Annualisation uses 252 trading days, Rf = 6.5%."""
    rets, b = prices.pct_change(), bench[BENCH].pct_change()
    rf_d, rows = RISK_FREE / TRADING_DAYS, []
    for code in prices:
        r = rets[code].dropna()
        n, ex = len(r), r - rf_d
        pair = pd.concat([r, b], axis=1, keys=["f", "b"]).dropna()
        lr = stats.linregress(pair["b"], pair["f"])          # OLS: fund = alpha + beta * bench
        active = pair["f"] - pair["b"]
        dd = prices[code] / prices[code].cummax() - 1
        var = np.percentile(r, 5)
        downside = np.sqrt((np.minimum(ex, 0) ** 2).mean())
        row = {
            "amfi_code": code,
            "ann_return_pct": ((1 + r).prod() ** (TRADING_DAYS / n) - 1) * 100,
            "ann_vol_pct": r.std() * np.sqrt(TRADING_DAYS) * 100,
            "sharpe": ex.mean() / r.std() * np.sqrt(TRADING_DAYS),
            "sortino": ex.mean() / downside * np.sqrt(TRADING_DAYS),
            "alpha_pct": lr.intercept * TRADING_DAYS * 100,
            "beta": lr.slope,
            "max_drawdown_pct": dd.min() * 100,
            "max_dd_trough_date": dd.idxmin().date(),
            "var95_pct": var * 100,
            "cvar95_pct": r[r <= var].mean() * 100,
            "tracking_error_pct": active.std() * np.sqrt(TRADING_DAYS) * 100,
            "info_ratio": active.mean() * TRADING_DAYS / (active.std() * np.sqrt(TRADING_DAYS)),
        }
        for y in (1, 3, 5):  # CAGR on trading-day counts, NaN if history is shorter
            k = TRADING_DAYS * y
            row[f"cagr_{y}y_pct"] = ((prices[code].iloc[-1] / prices[code].iloc[-k - 1]) ** (1 / y) - 1) * 100 if len(prices) > k else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def build_scorecard(m):
    """Composite 0-100 score: 30% 3Y return, 25% Sharpe, 20% Alpha, 15% expense (inverse), 10% max drawdown."""
    fund = read_table("dim_fund")[["amfi_code", "fund_house", "scheme_name", "category", "sub_category", "plan", "risk_category", "expense_ratio_pct"]]
    aum = read_table("fact_performance")[["amfi_code", "aum_crore"]]
    s = m.merge(fund, on="amfi_code").merge(aum, on="amfi_code")
    rk = lambda col, asc=True: s[col].rank(pct=True, ascending=asc)
    s["score"] = 100 * (0.30 * rk("cagr_3y_pct") + 0.25 * rk("sharpe") + 0.20 * rk("alpha_pct")
                        + 0.15 * rk("expense_ratio_pct", False) + 0.10 * rk("max_drawdown_pct"))
    return s.sort_values("score", ascending=False).reset_index(drop=True).round(3)


def compute_all():
    prices, bench = load_prices()
    return build_scorecard(fund_metrics(prices, bench)), prices, bench


# %%
def plot_benchmark(score, prices, bench, years=3):
    """Top-5 funds vs Nifty 50 / Nifty 100, rebased to 100."""
    start = prices.index[-1] - pd.DateOffset(years=years)
    fig, ax = plt.subplots(figsize=(11, 5))
    for code, name in score.head(5)[["amfi_code", "scheme_name"]].values:
        p = prices.loc[start:, code]
        (p / p.iloc[0] * 100).plot(ax=ax, label=name, lw=1.2)
    for idx in ("NIFTY50", "NIFTY100"):
        p = bench.loc[start:, idx]
        (p / p.iloc[0] * 100).plot(ax=ax, label=idx, lw=2, ls="--", color="k" if idx == "NIFTY50" else "grey")
    ax.set(title=f"Top 5 funds vs benchmarks ({years}Y, base=100)", ylabel="Indexed value")
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(CHARTS / "benchmark_chart.png", dpi=140)
    plt.show()
    plt.close()


def plot_rolling_sharpe(score, prices, window=90):
    """Rolling 90-day Sharpe for the 5 top-scoring funds."""
    rets = prices.pct_change()
    fig, ax = plt.subplots(figsize=(11, 5))
    for code, name in score.head(5)[["amfi_code", "scheme_name"]].values:
        r = rets[code]
        ((r - RISK_FREE / TRADING_DAYS).rolling(window).mean() / r.rolling(window).std() * np.sqrt(TRADING_DAYS)).plot(ax=ax, label=name, lw=1)
    ax.axhline(0, color="k", lw=0.8)
    ax.set(title=f"Rolling {window}-day Sharpe ratio", ylabel="Sharpe")
    ax.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(CHARTS / "rolling_sharpe_chart.png", dpi=140)
    plt.show()
    plt.close()


# %%
def main():
    score, prices, bench = compute_all()
    prices.pct_change().dropna(how="all").to_csv(PROC / "returns_computed.csv")
    score[["amfi_code", "scheme_name", "cagr_1y_pct", "cagr_3y_pct", "cagr_5y_pct", "ann_return_pct"]].to_csv(PROC / "cagr_report.csv", index=False)
    score[["amfi_code", "scheme_name", "sharpe", "sortino"]].to_csv(PROC / "sharpe_sortino_values.csv", index=False)
    score[["amfi_code", "scheme_name", "alpha_pct", "beta", "tracking_error_pct", "info_ratio"]].to_csv(PROC / "alpha_beta.csv", index=False)
    score[["amfi_code", "scheme_name", "max_drawdown_pct", "max_dd_trough_date"]].to_csv(PROC / "max_drawdown.csv", index=False)
    score[["amfi_code", "scheme_name", "var95_pct", "cvar95_pct"]].to_csv(PROC / "var_cvar_report.csv", index=False)
    score.to_csv(PROC / "fund_scorecard.csv", index=False)
    plot_benchmark(score, prices, bench)
    plot_rolling_sharpe(score, prices)
    print(score[["scheme_name", "cagr_3y_pct", "sharpe", "alpha_pct", "max_drawdown_pct", "score"]].head(10).to_string())
    return score


if __name__ == "__main__":
    main()
