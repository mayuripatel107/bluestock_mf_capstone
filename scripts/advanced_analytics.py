# %% [markdown]
# # Advanced analytics (Day 6): investor cohorts, SIP continuity, sector concentration (HHI)
# %%
import sys
from pathlib import Path

sys.path.append(str(Path.cwd().parent / "scripts"))
import matplotlib.pyplot as plt
import pandas as pd

from config import CHARTS, PROC, read_table


# %%
def cohort_analysis(tx):
    """Cohort = year of an investor's first transaction."""
    tx = tx.copy()
    tx["cohort"] = tx.groupby("investor_id")["transaction_date"].transform("min").dt.year
    sip = tx[tx["transaction_type"] == "SIP"]
    out = pd.DataFrame({
        "investors": tx.groupby("cohort")["investor_id"].nunique(),
        "avg_sip_inr": sip.groupby("cohort")["amount_inr"].mean(),
        "total_invested_inr": tx[tx["transaction_type"] != "Redemption"].groupby("cohort")["amount_inr"].sum(),
        "top_fund_code": tx.groupby("cohort")["amfi_code"].agg(lambda s: s.value_counts().index[0]),
    }).reset_index()
    names = read_table("dim_fund").set_index("amfi_code")["scheme_name"]
    out["top_fund"] = out["top_fund_code"].map(names)
    return out.round(1)


def sip_continuity(tx, min_sips=6, gap_days=35):
    """Average gap between SIPs per investor; gap > 35 days => 'at-risk'."""
    sip = tx[tx["transaction_type"] == "SIP"].sort_values("transaction_date")
    g = sip.groupby("investor_id")["transaction_date"].agg(n_sips="count", gaps=lambda s: s.diff().dt.days.mean())
    g = g[g["n_sips"] >= min_sips].rename(columns={"gaps": "avg_gap_days"}).reset_index()
    g["at_risk"] = g["avg_gap_days"] > gap_days
    return g.round(1)


def sector_hhi():
    """HHI of sector weights per equity fund (weights re-based to 100%; 10,000 = single sector)."""
    p = read_table("fact_portfolio")
    sec = p.groupby(["amfi_code", "sector"])["weight_pct"].sum().reset_index()
    sec["share"] = sec["weight_pct"] / sec.groupby("amfi_code")["weight_pct"].transform("sum")
    h = (sec.assign(sq=sec["share"] ** 2 * 10000).groupby("amfi_code")["sq"].sum().rename("hhi").reset_index())
    h["top_sector"] = h["amfi_code"].map(sec.loc[sec.groupby("amfi_code")["weight_pct"].idxmax()].set_index("amfi_code")["sector"])
    h = h.merge(read_table("dim_fund")[["amfi_code", "scheme_name"]], on="amfi_code")
    return h.sort_values("hhi", ascending=False).round(0)


# %%
def main():
    tx = read_table("fact_transactions", ["transaction_date"])
    cohort, cont, hhi = cohort_analysis(tx), sip_continuity(tx), sector_hhi()
    cohort.to_csv(PROC / "cohort_analysis.csv", index=False)
    cont.to_csv(PROC / "sip_continuity.csv", index=False)
    hhi.to_csv(PROC / "sector_hhi.csv", index=False)
    top = hhi.head(15).iloc[::-1]
    plt.figure(figsize=(9, 6))
    plt.barh(top["scheme_name"], top["hhi"], color="#1f5fbf")
    plt.title("Sector concentration (HHI) - most concentrated equity funds")
    plt.tight_layout()
    plt.savefig(CHARTS / "sector_hhi.png", dpi=140)
    plt.show()
    plt.close()
    print(cohort.to_string(index=False))
    print(f"\nSIP investors with 6+ SIPs: {len(cont)}, at-risk (gap > 35d): {int(cont['at_risk'].sum())}")
    print(hhi.head(5)[["scheme_name", "hhi", "top_sector"]].to_string(index=False))


if __name__ == "__main__":
    main()
