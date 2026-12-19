CREATE TABLE dim_fund (
  amfi_code TEXT PRIMARY KEY, fund_house TEXT, scheme_name TEXT, category TEXT, sub_category TEXT,
  plan TEXT, launch_date TEXT, benchmark TEXT, expense_ratio_pct REAL, exit_load_pct REAL,
  min_sip_amount INTEGER, min_lumpsum_amount INTEGER, fund_manager TEXT, risk_category TEXT,
  sebi_category_code TEXT);
CREATE TABLE dim_date (
  date_id INTEGER PRIMARY KEY, date TEXT, year INTEGER, month INTEGER, quarter INTEGER, is_weekday INTEGER);
CREATE TABLE fact_nav (
  amfi_code TEXT, date TEXT, nav REAL, daily_return_pct REAL,
  PRIMARY KEY (amfi_code, date), FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code));
CREATE TABLE fact_transactions (
  tx_id INTEGER PRIMARY KEY, investor_id TEXT, transaction_date TEXT, amfi_code TEXT, transaction_type TEXT,
  amount_inr INTEGER, state TEXT, city TEXT, city_tier TEXT, age_group TEXT, gender TEXT,
  annual_income_lakh REAL, payment_mode TEXT, kyc_status TEXT,
  FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code));
CREATE TABLE fact_performance (
  amfi_code TEXT PRIMARY KEY, scheme_name TEXT, fund_house TEXT, category TEXT, plan TEXT,
  return_1yr_pct REAL, return_3yr_pct REAL, return_5yr_pct REAL, benchmark_3yr_pct REAL, alpha REAL,
  beta REAL, sharpe_ratio REAL, sortino_ratio REAL, std_dev_ann_pct REAL, max_drawdown_pct REAL,
  aum_crore REAL, expense_ratio_pct REAL, morningstar_rating INTEGER, risk_grade TEXT,
  negative_sharpe_flag INTEGER, expense_flag INTEGER, as_of_date TEXT,
  FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code));
CREATE TABLE fact_portfolio (
  amfi_code TEXT, stock_symbol TEXT, stock_name TEXT, sector TEXT, weight_pct REAL,
  market_value_cr REAL, current_price_inr REAL, portfolio_date TEXT,
  FOREIGN KEY (amfi_code) REFERENCES dim_fund(amfi_code));
CREATE TABLE fact_aum (date TEXT, fund_house TEXT, aum_lakh_crore REAL, aum_crore REAL, num_schemes INTEGER);
CREATE TABLE fact_sip_industry (
  month TEXT PRIMARY KEY, sip_inflow_crore REAL, active_sip_accounts_crore REAL,
  new_sip_accounts_lakh REAL, sip_aum_lakh_crore REAL, yoy_growth_pct REAL);
CREATE TABLE fact_category_inflows (month TEXT, category TEXT, net_inflow_crore REAL);
CREATE TABLE fact_folio (
  month TEXT PRIMARY KEY, total_folios_crore REAL, equity_folios_crore REAL, debt_folios_crore REAL,
  hybrid_folios_crore REAL, others_folios_crore REAL);
CREATE TABLE fact_benchmark (date TEXT, index_name TEXT, close_value REAL, PRIMARY KEY (index_name, date));
CREATE INDEX ix_nav_date ON fact_nav(date);
CREATE INDEX ix_tx_code ON fact_transactions(amfi_code);
CREATE INDEX ix_tx_date ON fact_transactions(transaction_date);
CREATE INDEX ix_tx_investor ON fact_transactions(investor_id);
CREATE INDEX ix_port_code ON fact_portfolio(amfi_code);
