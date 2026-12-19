"""Bluestock MF Analytics - Streamlit dashboard (alternative to Power BI).

Run (after `python run_pipeline.py`):  streamlit run dashboard/streamlit_app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import pandas as pd
import plotly.express as px
import streamlit as st

import compute_metrics as cm
from config import read_table

st.set_page_config("Bluestock MF Analytics", "📈", layout="wide")


@st.cache_data
def table(name, dates=None):
    return read_table(name, dates)


@st.cache_data
def metrics():
    score, prices, bench = cm.compute_all()
    return score, prices, bench


page = st.sidebar.radio("Page", ["Industry overview", "Fund performance", "Investor analytics", "SIP & market trends"])
st.title(f"Bluestock Mutual Fund Analytics - {page}")

if page == "Industry overview":
    aum, sip, fol = table("fact_aum"), table("fact_sip_industry"), table("fact_folio")
    houses = st.sidebar.multiselect("Fund house", sorted(aum["fund_house"].unique()), default=sorted(aum["fund_house"].unique()))
    years = st.sidebar.multiselect("Year", sorted(aum["date"].str[:4].unique()), default=sorted(aum["date"].str[:4].unique()))
    a = aum[aum["fund_house"].isin(houses) & aum["date"].str[:4].isin(years)]
    last = a[a["date"] == a["date"].max()]
    c = st.columns(4)
    c[0].metric(f"AUM, selected AMCs ({a['date'].max()})", f"Rs {last['aum_crore'].sum()/1e5:,.2f} L Cr")
    c[1].metric(f"SIP inflow ({sip['month'].iloc[-1]})", f"Rs {sip['sip_inflow_crore'].iloc[-1]:,.0f} Cr")
    c[2].metric("Folios", f"{fol['total_folios_crore'].iloc[-1]} Cr")
    c[3].metric("Schemes tracked", len(table("dim_fund")))
    st.plotly_chart(px.line(a.groupby("date", as_index=False)["aum_crore"].sum(), x="date", y="aum_crore", title="AUM trend (Rs crore)"), width="stretch")
    st.plotly_chart(px.bar(last.sort_values("aum_crore"), x="aum_crore", y="fund_house", orientation="h", title="AUM by fund house (latest quarter)"), width="stretch")
    st.plotly_chart(px.line(fol, x="month", y=["equity_folios_crore", "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"], title="Folio count by type (crore)"), width="stretch")

elif page == "Fund performance":
    score, prices, bench = metrics()
    f = st.sidebar
    h = f.multiselect("Fund house", sorted(score["fund_house"].unique()), default=sorted(score["fund_house"].unique()))
    cat = f.multiselect("Category", sorted(score["category"].unique()), default=sorted(score["category"].unique()))
    plan = f.multiselect("Plan", sorted(score["plan"].unique()), default=sorted(score["plan"].unique()))
    s = score[score["fund_house"].isin(h) & score["category"].isin(cat) & score["plan"].isin(plan)]
    if s.empty:
        st.warning("No fund matches these filters."); st.stop()
    st.plotly_chart(px.scatter(s, x="ann_vol_pct", y="ann_return_pct", size="aum_crore", color="category", hover_name="scheme_name", title="Return vs risk (bubble = AUM)"), width="stretch")
    st.subheader("Fund scorecard")
    cols = ["scheme_name", "score", "cagr_1y_pct", "cagr_3y_pct", "sharpe", "sortino", "alpha_pct", "beta", "max_drawdown_pct", "var95_pct", "expense_ratio_pct"]
    st.dataframe(s[cols], width="stretch", hide_index=True)
    pick = st.selectbox("Fund to chart", s["scheme_name"])
    code = s.loc[s["scheme_name"] == pick, "amfi_code"].iloc[0]
    idx = pd.DataFrame({pick: prices[code], "NIFTY50": bench["NIFTY50"], "NIFTY100": bench["NIFTY100"]})
    st.plotly_chart(px.line(idx / idx.iloc[0] * 100, title="NAV vs benchmarks (base 100)"), width="stretch")

elif page == "Investor analytics":
    tx = table("fact_transactions", ["transaction_date"])
    f = st.sidebar
    st_ = f.multiselect("State", sorted(tx["state"].unique()), default=sorted(tx["state"].unique()))
    age = f.multiselect("Age group", sorted(tx["age_group"].unique()), default=sorted(tx["age_group"].unique()))
    tier = f.multiselect("City tier", sorted(tx["city_tier"].unique()), default=sorted(tx["city_tier"].unique()))
    t = tx[tx["state"].isin(st_) & tx["age_group"].isin(age) & tx["city_tier"].isin(tier)]
    sip = t[t["transaction_type"] == "SIP"]
    c = st.columns(3)
    c[0].metric("Transaction value", f"Rs {t['amount_inr'].sum()/1e7:,.1f} Cr")
    c[1].metric("Transactions", f"{len(t):,}")
    c[2].metric("Average SIP", f"Rs {sip['amount_inr'].mean():,.0f}" if len(sip) else "-")
    l, r = st.columns(2)
    l.plotly_chart(px.bar(t.groupby("state", as_index=False)["amount_inr"].sum().sort_values("amount_inr"), x="amount_inr", y="state", orientation="h", title="Amount by state"), width="stretch")
    r.plotly_chart(px.pie(t, names="transaction_type", values="amount_inr", hole=0.5, title="SIP vs Lumpsum vs Redemption"), width="stretch")
    l.plotly_chart(px.bar(sip.groupby("age_group", as_index=False)["amount_inr"].mean(), x="age_group", y="amount_inr", title="Average SIP by age group"), width="stretch")
    m = t.assign(month=t["transaction_date"].dt.to_period("M").astype(str)).groupby("month", as_index=False).size()
    r.plotly_chart(px.line(m, x="month", y="size", title="Monthly transactions"), width="stretch")

else:
    sip, cat = table("fact_sip_industry"), table("fact_category_inflows")
    bench = table("fact_benchmark")
    n50 = bench[bench["index_name"] == "NIFTY50"].assign(month=lambda d: d["date"].str[:7]).groupby("month", as_index=False)["close_value"].last()
    yrs = st.sidebar.multiselect("Year", sorted(sip["month"].str[:4].unique()), default=sorted(sip["month"].str[:4].unique()))
    cats = st.sidebar.multiselect("Category", sorted(cat["category"].unique()), default=sorted(cat["category"].unique()))
    s = sip[sip["month"].str[:4].isin(yrs)].merge(n50, on="month", how="left")
    c = st.columns(2)
    c[0].metric("Active SIP accounts", f"{s['active_sip_accounts_crore'].iloc[-1]} Cr")
    c[1].metric("SIP inflow YoY", f"{s['yoy_growth_pct'].iloc[-1]}%")
    from plotly.subplots import make_subplots
    import plotly.graph_objects as go
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=s["month"], y=s["sip_inflow_crore"], name="SIP inflow (Rs Cr)")
    fig.add_scatter(x=s["month"], y=s["close_value"], name="Nifty 50", secondary_y=True)
    st.plotly_chart(fig, width="stretch")
    cc = cat[cat["category"].isin(cats)]
    st.plotly_chart(px.imshow(cc.pivot(index="category", columns="month", values="net_inflow_crore"), color_continuous_scale="RdYlGn", color_continuous_midpoint=0, aspect="auto", title="Net inflow by category (Rs crore)"), width="stretch")
    top = cc.groupby("category", as_index=False)["net_inflow_crore"].sum().nlargest(5, "net_inflow_crore")
    st.plotly_chart(px.bar(top, x="category", y="net_inflow_crore", title="Top 5 categories by net inflow"), width="stretch")
