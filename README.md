# Bluestock Mutual Fund Analytics Platform (Capstone)

ETL -> SQLite star schema -> risk/return analytics -> EDA -> interactive dashboard.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run
```bash
python run_pipeline.py                      # ETL, 10 SQL queries, metrics, advanced analytics, 15 EDA charts
streamlit run dashboard/streamlit_app.py    # 4-page dashboard (alternative to Power BI)
python scripts/recommender.py Moderate      # fund recommender (Low | Moderate | High | Very High)
python scripts/live_nav_fetch.py            # live NAV from mfapi.in (needs internet)
jupyter lab                                 # notebooks/ (03 EDA, 04 performance, 05 advanced)
```

## Layout
| Path | What |
|---|---|
| `data/raw/` | the 10 provided CSVs (+ `live/` API downloads) |
| `data/processed/` | clean CSVs (`clean_*.csv`, usable directly in Power BI/Tableau), metrics CSVs, scorecard |
| `data/db/bluestock_mf.db` | SQLite database (git-ignored; rebuilt by the ETL) |
| `scripts/` | `etl_pipeline.py`, `compute_metrics.py`, `advanced_analytics.py`, `eda_analysis.py`, `recommender.py`, `live_nav_fetch.py` |
| `sql/` | `schema.sql`, `queries.sql` |
| `reports/` | `data_quality_report.txt`, `query_results.txt`, `charts/` |

## Power BI / Tableau
Import the `data/processed/clean_*.csv` files (or connect to the SQLite DB via ODBC) and build the 4 pages described in the capstone PDF. `fund_scorecard.csv` holds all metrics.

## Method notes
- Sharpe/Sortino: Rf = 6.5%, daily excess returns annualised with sqrt(252). Alpha/Beta: OLS vs Nifty 100 (alpha = intercept x 252).
- CAGR uses trading-day counts (252/yr); 5Y is blank because history is only ~4.4 years.
- Scorecard weights: 30% 3Y CAGR, 25% Sharpe, 20% Alpha, 15% expense (inverse), 10% max drawdown (percentile ranks).
- Data is partly simulated (see PDF appendix), so some figures (very high alpha, almost all SIP investors "at-risk") reflect the generator, not real markets.
