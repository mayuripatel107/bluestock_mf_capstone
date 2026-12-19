# %% [markdown]
# # Exploratory data analysis (Day 3) - 15 charts, saved to reports/charts/
# %%
import sys
import warnings
from pathlib import Path

sys.path.append(str(Path.cwd().parent / "scripts"))
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from config import CHARTS, read_table

warnings.filterwarnings("ignore", message=".*non-interactive.*")
sns.set_theme(style="whitegrid")
n = 0


def save(title):
    """Number, title and save the current figure."""
    global n
    n += 1
    plt.title(title)
    plt.tight_layout()
    plt.savefig(CHARTS / f"eda_{n:02d}.png", dpi=130)
    plt.show()
    plt.close()


nav = read_table("fact_nav", ["date"]).pivot(index="date", columns="amfi_code", values="nav")
fund, perf = read_table("dim_fund"), read_table("fact_performance")
aum, sip, fol = read_table("fact_aum"), read_table("fact_sip_industry"), read_table("fact_folio")
cat, port = read_table("fact_category_inflows"), read_table("fact_portfolio")
tx = read_table("fact_transactions", ["transaction_date"])
ret = nav.pct_change().dropna()

# %% 1. NAV trend, all funds rebased to 100
plt.figure(figsize=(11, 5)); plt.plot(nav / nav.iloc[0] * 100, lw=0.7, alpha=0.7); plt.ylabel("NAV (base 100)")
save("1. NAV trend of 40 schemes, 2022-2026")
# %% 2. AUM by fund house, December of each year
a = aum[aum["date"].str[5:7] == "12"].assign(year=lambda d: d["date"].str[:4])
plt.figure(figsize=(11, 5)); sns.barplot(a, x="fund_house", y="aum_lakh_crore", hue="year"); plt.xticks(rotation=40, ha="right")
save("2. AUM by fund house (Rs lakh crore)")
# %% 3. SIP inflow trend
plt.figure(figsize=(11, 4)); plt.plot(sip["month"], sip["sip_inflow_crore"], marker="o", ms=3)
plt.xticks(sip["month"][::4], rotation=45); i = sip["sip_inflow_crore"].idxmax()
plt.annotate(f"Peak Rs {sip.loc[i,'sip_inflow_crore']:,.0f} Cr", (i, sip.loc[i, "sip_inflow_crore"]), xytext=(-110, -10), textcoords="offset points", arrowprops=dict(arrowstyle="->"))
save("3. Monthly SIP inflow (Rs crore)")
# %% 4. Category inflow heatmap
plt.figure(figsize=(12, 5)); sns.heatmap(cat.pivot(index="category", columns="month", values="net_inflow_crore"), cmap="RdYlGn", center=0)
save("4. Net inflow by category (Rs crore)")
# %% 5. Age group distribution
inv = tx.drop_duplicates("investor_id")
plt.figure(figsize=(5, 5)); inv["age_group"].value_counts().sort_index().plot.pie(autopct="%1.0f%%"); plt.ylabel("")
save("5. Investors by age group")
# %% 6. SIP amount by age group
plt.figure(figsize=(8, 4)); sns.boxplot(tx[tx["transaction_type"] == "SIP"], x="age_group", y="amount_inr", order=sorted(tx["age_group"].unique()), showfliers=False)
save("6. SIP amount by age group (Rs)")
# %% 7. Amount by state
plt.figure(figsize=(8, 5)); (tx.groupby("state")["amount_inr"].sum() / 1e7).sort_values().plot.barh(); plt.xlabel("Rs crore")
save("7. Transaction value by state")
# %% 8. T30 vs B30
plt.figure(figsize=(5, 5)); tx.groupby("city_tier")["amount_inr"].sum().plot.pie(autopct="%1.0f%%"); plt.ylabel("")
save("8. T30 vs B30 contribution")
# %% 9. Folio growth
plt.figure(figsize=(10, 4)); plt.plot(fol["month"], fol["total_folios_crore"], marker="o"); plt.xticks(fol["month"][::3], rotation=45); plt.ylabel("crore")
save("9. Industry folio count")
# %% 10. Correlation of daily returns, 10 largest funds
top = perf.nlargest(10, "aum_crore").set_index("amfi_code")["scheme_name"].str[:22]
plt.figure(figsize=(9, 7)); sns.heatmap(ret[top.index].rename(columns=top).corr(), annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1)
save("10. Return correlation, 10 largest funds")
# %% 11. Sector allocation donut
sec = port.groupby("sector")["weight_pct"].sum().sort_values(ascending=False)
plt.figure(figsize=(7, 7)); plt.pie(sec, labels=sec.index, autopct="%1.0f%%", wedgeprops=dict(width=0.45), textprops={"fontsize": 8})
save("11. Sector weights across equity portfolios")
# %% 12. Monthly transaction volume by type
m = tx.assign(month=tx["transaction_date"].dt.to_period("M").astype(str)).groupby(["month", "transaction_type"])["amount_inr"].sum().unstack() / 1e7
m.plot(figsize=(10, 4)); plt.ylabel("Rs crore"); plt.xticks(rotation=45)
save("12. Monthly transaction value by type")
# %% 13. Expense ratio by category
plt.figure(figsize=(8, 4)); sns.boxplot(fund, x="sub_category", y="expense_ratio_pct"); plt.xticks(rotation=30)
save("13. Expense ratio by sub-category")
# %% 14. Risk vs return
plt.figure(figsize=(8, 5)); sns.scatterplot(perf, x="std_dev_ann_pct", y="return_3yr_pct", hue="category", size="aum_crore", sizes=(30, 400), alpha=0.7)
save("14. 3Y return vs volatility (bubble = AUM)")
# %% 15. Payment mode by gender
plt.figure(figsize=(8, 4)); sns.countplot(tx, x="payment_mode", hue="gender")
save("15. Payment mode by gender")
